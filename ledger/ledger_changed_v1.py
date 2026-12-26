import cv2
import numpy as np


def _luma_and_green(mp):
    """Extract full-resolution luma Y, Cr-Cb warmth, and friendly-green mask
    calibrated to real friendly icon BGR=(165, 197, 104) under 4:2:0 subsampling.
    """
    b, g, r = cv2.split(mp)
    b_i = b.astype(np.int16)
    g_i = g.astype(np.int16)
    r_i = r.astype(np.int16)

    # Full-resolution luma (survives 4:2:0 chroma subsampling at full 1:1 sharpness)
    y = (0.114 * b_i + 0.587 * g_i + 0.299 * r_i).astype(np.float32)

    # Real friendly green is near BGR=(165, 197, 104) -> G high, B > R + 25, G > R + 45
    green = (
        (g_i >= 145)
        & (b_i >= 115)
        & ((g_i - r_i) >= 45)
        & ((b_i - r_i) >= 20)
    )

    # Chroma redness index (R - B): negative on friendly green (-61), rises toward 0+
    # when red torpedo paint (B50 G50 R167) blends onto or beside the icon.
    warmth = (r_i - b_i).astype(np.float32)
    return y, warmth, green


def changed_on_green(before, now, land=None):
    """Find red torpedo marks on or beside a bright green friendly ship icon
    using full-resolution luma darkening + subtle warmth shift against recent frames.

    Parameters
    ----------
    before : list of np.ndarray
        Last up to 10 minimap BGR frames (oldest -> newest, 4 FPS).
    now : np.ndarray
        Current 343x343x3 BGR minimap frame.
    land : np.ndarray of bool or None
        Optional 343x343 land mask.

    Returns
    -------
    list of (float, float)
        Sub-pixel (x, y) centers of newly darkened warm spots on or beside green icons.
    """
    if now is None or not before or len(before) < 2:
        return []

    y_now, w_now, g_now = _luma_and_green(now)

    # Look back 2 to 4 frames (0.5 to 1.0 s at 4 FPS):
    # - Long enough that a moving torpedo (1.3..2.6 px/s -> 0.7..2.6 px) was NOT at (x, y) yet.
    # - Short enough that the friendly ship icon (<= 0.8 px/s) moved <= 0.4..0.8 px.
    ref_frames = before[-4:-1] if len(before) >= 4 else before[:-1]
    if not ref_frames:
        return []

    y_refs = []
    w_refs = []
    g_refs = []
    for frm in ref_frames:
        yr, wr, gr = _luma_and_green(frm)
        y_refs.append(yr)
        w_refs.append(wr)
        g_refs.append(gr)

    # Best (brightest) recent luma and green presence across the short lookback window
    y_prev_max = np.max(np.stack(y_refs, axis=0), axis=0)
    w_prev_min = np.min(np.stack(w_refs, axis=0), axis=0)
    g_any = g_now | np.any(np.stack(g_refs, axis=0), axis=0)

    # Search strictly on or within 2 px of a bright green friendly icon
    green_roi = cv2.dilate(g_any.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0

    # 1. Sudden luma drop (green ~166 -> red-over-green ~85, or water/edge darkened by red)
    luma_drop = y_prev_max - y_now

    # 2. Color shifts toward red even slightly (e.g., R - B rises by >= 14 from -61 toward -45..+20)
    warm_shift = w_now - w_prev_min

    # Suppress false alarms from the green icon's own slow drift (<= 0.8 px/s) and
    # its internal dark class stripes:
    # - A moving green icon's trailing edge or internal dark stripe shifts luma WITHOUT
    #   warming toward red (warm_shift stays near 0 or drops as blue/green water returns).
    # - Require BOTH a crisp luma drop (>= 26) AND a positive redward chroma shift (>= 14),
    #   or a strong luma drop (>= 42) when warmth already beats cool water/green (w_now >= -28).
    cand = (
        green_roi
        & (
            ((luma_drop >= 26.0) & (warm_shift >= 14.0))
            | ((luma_drop >= 42.0) & (w_now >= -28.0) & (warm_shift >= 6.0))
        )
    ).astype(np.uint8)

    if land is not None:
        cand[land] = 0

    # Reject long trailing edges along a moving icon's hull or horizontal text spans:
    # A torpedo smear is compact (<= 8x8 px, area 2..28 px), whereas an icon's trailing
    # edge or dark stripe is thin/elongated or sits on the trailing rim only.
    n, lbl, stats, _ = cv2.connectedComponentsWithStats(cand, connectivity=8)
    marks = []

    for i in range(1, n):
        x, y, w, h, area = stats[i]
        if not (2 <= area <= 28 and w <= 8 and h <= 8):
            continue

        # Reject 1-px-thin crescent arcs caused by a green icon stepping 0.5 px sideways
        if area >= 5 and (max(w, h) / float(min(w, h))) >= 3.2:
            continue

        comp = (lbl[y : y + h, x : x + w] == i).astype(np.float64)
        # Weight centroid by combined luma drop and redward warmth shift
        score_patch = np.maximum(
            1.0,
            luma_drop[y : y + h, x : x + w].astype(np.float64)
            + np.maximum(0.0, warm_shift[y : y + h, x : x + w].astype(np.float64)),
        )
        weights = comp * score_patch
        tot = weights.sum()
        if tot <= 0.0:
            continue

        cx = x + (weights.sum(axis=0) * np.arange(w)).sum() / tot
        cy = y + (weights.sum(axis=1) * np.arange(h)).sum() / tot
        marks.append((float(cx), float(cy)))

    return marks

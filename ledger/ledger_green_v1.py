import cv2
import numpy as np


def red_on_green(mp, land=None):
    """Find red torpedo marks on or beside a bright green friendly ship icon
    that brightness-tophat dots() misses, including under 4:2:0 capture-card chroma.

    Parameters
    ----------
    mp : np.ndarray
        343x343x3 BGR minimap frame.
    land : np.ndarray of bool or None
        Optional 343x343 land mask.

    Returns
    -------
    list of (float, float)
        Sub-pixel (x, y) centers of red torpedo marks overlapping or touching
        bright green friendly icons.
    """
    b, g, r = cv2.split(mp)
    b_i = b.astype(np.int16)
    g_i = g.astype(np.int16)
    r_i = r.astype(np.int16)

    # 1. Locate bright green friendly icons (high G well above both R and B).
    #    Friendly minimap icons sit near bright lime/emerald green; under 4:2:0
    #    half-resolution chroma, edge pixels bleed slightly into adjacent water.
    green_core = (g_i >= 135) & ((g_i - r_i) >= 35) & ((g_i - b_i) >= 40)

    # Expand 3 px around bright green cores so we search ONLY inside or right
    # alongside a friendly icon—guaranteeing zero new false alarms across open water,
    # islands, capture circles, or distant red ship names.
    green_roi = cv2.dilate(green_core.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0

    # 2. Chromaticity-first red detector inside `green_roi`:
    #    - Why brightness tophat fails: a bright green icon has high luma (Y), so a red
    #      torpedo (BGR ~ 50, 50, 167) blended onto or beside green creates NO positive
    #      luma spike (t = tophat(Y) stays <= 0 or < 14).
    #    - What survives 4:2:0 chroma subsampling:
    #      * Pure/beside green: R clearly beats G and B (r - g >= 18, r - b >= 38).
    #      * Directly on top of bright green: alpha-blended red + green produces an
    #        amber/yellowish shift where R rises sharply (r >= 135, r - b >= 55) while
    #        G stays high (r - g >= -25), unlike pure green (r - g <= -35) or white/cyan
    #        (high B).
    on_or_beside_red = (
        green_roi
        & (r_i >= 130)
        & ((r_i - b_i) >= 42)
        & ((r_i - g_i) >= -22)
    ).astype(np.uint8)

    if land is not None:
        on_or_beside_red[land] = 0

    # 3. Wipe any horizontal red ship-name text overlapping a green icon
    #    (same 1x9 run guard used in red_v2.py so enemy names crossing an ally don't trigger)
    wide = cv2.dilate(on_or_beside_red, np.ones((1, 9), np.uint8))
    n_w, lbl_w, st_w, _ = cv2.connectedComponentsWithStats(wide, connectivity=8)
    for i in range(1, n_w):
        w_box = st_w[i][cv2.CC_STAT_WIDTH]
        h_box = st_w[i][cv2.CC_STAT_HEIGHT]
        if w_box >= 14 and (w_box / max(1, h_box)) >= 2.1:
            on_or_beside_red[lbl_w == i] = 0

    # 4. Extract compact torpedo-sized blobs (2..36 px area, <= 10x10 px)
    #    and weight centroids by (R - B) warmth rather than luma tophat.
    warm_weight = np.maximum(1.0, (r_i - b_i).astype(np.float64))
    n, lbl, stats, _ = cv2.connectedComponentsWithStats(on_or_beside_red, connectivity=8)
    marks = []

    for i in range(1, n):
        x, y, w, h, area = stats[i]
        if not (2 <= area <= 36 and w <= 10 and h <= 10):
            continue

        comp = (lbl[y : y + h, x : x + w] == i).astype(np.float64)
        weights = comp * warm_weight[y : y + h, x : x + w]
        tot = weights.sum()
        if tot <= 0.0:
            continue

        cx = x + (weights.sum(axis=0) * np.arange(w)).sum() / tot
        cy = y + (weights.sum(axis=1) * np.arange(h)).sum() / tot
        marks.append((float(cx), float(cy)))

    return marks

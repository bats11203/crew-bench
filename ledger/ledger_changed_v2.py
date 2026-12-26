import math
import cv2
import numpy as np


def _extract_features(mp):
    """Full-resolution luma Y, redward chroma (R - B), and friendly-green mask
    calibrated to BGR=(165, 197, 104).
    """
    b, g, r = cv2.split(mp)
    b_i = b.astype(np.int16)
    g_i = g.astype(np.int16)
    r_i = r.astype(np.int16)

    y = (0.114 * b_i + 0.587 * g_i + 0.299 * r_i).astype(np.float32)
    warmth = (r_i - b_i).astype(np.float32)
    green = (
        (g_i >= 145)
        & (b_i >= 115)
        & ((g_i - r_i) >= 45)
        & ((b_i - r_i) >= 20)
    )
    return y, warmth, green


def _green_icon_boxes(green_mask, land=None):
    """Locate individual green friendly ship icons as (cx, cy, x0, y0, x1, y1, area)."""
    g_u8 = green_mask.astype(np.uint8)
    if land is not None:
        g_u8[land] = 0

    # Bridge 1-px internal dark class stripes inside a friendly icon
    bridged = cv2.morphologyEx(g_u8, cv2.MORPH_CLOSE, np.ones((2, 2), np.uint8))
    n, lbl, stats, _ = cv2.connectedComponentsWithStats(bridged, connectivity=8)

    H, W = green_mask.shape
    icons = []
    for i in range(1, n):
        x, y, w, h, area = stats[i]
        # Friendly ship icons are 7-10 px across (area ~14..85 px; larger blobs are overlapping icons)
        if area < 12 or max(w, h) < 4:
            continue
        # Reject long green text labels (names are wide and thin)
        if w >= 14 and (w / max(1.0, float(h))) >= 2.2:
            continue

        comp = (lbl[y : y + h, x : x + w] == i).astype(np.float64)
        tot = comp.sum()
        if tot <= 0.0:
            continue
        cx = x + (comp.sum(axis=0) * np.arange(w)).sum() / tot
        cy = y + (comp.sum(axis=1) * np.arange(h)).sum() / tot

        # Pad ROI by 3 px to include torpedoes passing right beside the icon
        x0 = max(0, x - 3)
        y0 = max(0, y - 3)
        x1 = min(W, x + w + 3)
        y1 = min(H, y + h + 3)
        icons.append((float(cx), float(cy), x0, y0, x1, y1, int(area)))

    return icons


def _align_patch_subpixel(y_ref, cx_ref, cy_ref, y_now, x0, y0, x1, y1, max_shift_px=2.0):
    """Slide the earlier icon luma patch over the current frame at 0.25-px steps
    to find the sub-pixel shift (dx, dy) that minimizes L1 residual, then return
    the sub-pixel warped reference luma and warmth patches in the current icon's frame.
    """
    H, W = y_now.shape
    pw = x1 - x0
    ph = y1 - y0
    if pw < 4 or ph < 4:
        return None, None, 999.0

    # Integer center offset from reference icon center to current icon ROI origin
    # Current patch covers [x0..x1), [y0..y1) around (cx_now, cy_now).
    # We search candidate shifts around the coarse displacement (dx0, dy0).
    cur_patch = y_now[y0:y1, x0:x1]

    # Sample grid in current frame coordinates
    yy_cur, xx_cur = np.mgrid[y0:y1, x0:x1].astype(np.float32)

    best_err = 1e18
    best_dx = 0.0
    best_dy = 0.0

    # Coarse 0.5-px search over [-max_shift_px, +max_shift_px]
    steps_coarse = np.arange(-max_shift_px, max_shift_px + 0.01, 0.5, dtype=np.float32)
    for dy in steps_coarse:
        for dx in steps_coarse:
            map_x = xx_cur - dx
            map_y = yy_cur - dy
            if map_x.min() < 0 or map_x.max() >= W - 1 or map_y.min() < 0 or map_y.max() >= H - 1:
                continue
            warped = cv2.remap(
                y_ref, map_x, map_y, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE
            )
            # Robust L1 error (trimmed mean of lowest 80% residuals so a small torpedo dot
            # entering the patch does not pull the icon registration off-center)
            diff = np.abs(warped - cur_patch).ravel()
            k_trim = max(4, int(0.80 * diff.size))
            err = float(np.partition(diff, k_trim - 1)[:k_trim].mean())
            if err < best_err:
                best_err = err
                best_dx = float(dx)
                best_dy = float(dy)

    # Fine 0.20-px refinement around (best_dx, best_dy)
    steps_fine = np.arange(-0.4, 0.41, 0.2, dtype=np.float32)
    for ddy in steps_fine:
        for ddx in steps_fine:
            dx = best_dx + float(ddx)
            dy = best_dy + float(ddy)
            map_x = xx_cur - dx
            map_y = yy_cur - dy
            if map_x.min() < 0 or map_x.max() >= W - 1 or map_y.min() < 0 or map_y.max() >= H - 1:
                continue
            warped = cv2.remap(
                y_ref, map_x, map_y, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE
            )
            diff = np.abs(warped - cur_patch).ravel()
            k_trim = max(4, int(0.80 * diff.size))
            err = float(np.partition(diff, k_trim - 1)[:k_trim].mean())
            if err < best_err:
                best_err = err
                best_dx = dx
                best_dy = dy

    return best_dx, best_dy, best_err


def changed_on_green(before, now, land=None, fps=4.0, max_overlap_area=72):
    """Detect red torpedo marks on or beside green friendly icons by registering each
    green icon to sub-pixel accuracy across frames so its hull edges and dark class
    stripes cancel out cleanly.

    Parameters
    ----------
    before : list of np.ndarray
        Recent minimap BGR frames (oldest -> newest, at `fps` = 4.0 Hz).
    now : np.ndarray
        Current 343x343x3 BGR minimap frame.
    land : np.ndarray of bool or None
        Optional 343x343 land mask.
    fps : float
        Frame rate (default 4.0 Hz).
    max_overlap_area : int
        Skip/limit icons whose merged green blob exceeds `max_overlap_area` px
        (two friendly ships overlapping and sliding past each other cannot be
        aligned by a single rigid shift).

    Returns
    -------
    list of (float, float)
        Sub-pixel (x, y) centers of detected red torpedo marks on/beside green icons.
    """
    if now is None or not before or len(before) < 2:
        return []

    y_now, w_now, g_now = _extract_features(now)
    icons_now = _green_icon_boxes(g_now, land=land)
    if not icons_now:
        return []

    # Use a reference frame ~0.50 to 0.75 s earlier (2 to 3 frames back at 4 FPS):
    # - Friendly ship moves <= 0.8 px/s -> <= 0.4 to 0.6 px total shift (well inside sub-pixel search).
    # - Torpedo moves 1.3 to 2.6 px/s -> 0.7 to 2.0 px travel, separating cleanly from the hull.
    lag = min(3, len(before) - 1)
    ref_frame = before[-1 - lag] if len(before) >= (lag + 1) else before[0]
    y_ref, w_ref, g_ref = _extract_features(ref_frame)
    icons_ref = _green_icon_boxes(g_ref, land=land)
    if not icons_ref:
        return []

    dt_s = max(0.25, lag / float(fps))
    max_ship_travel_px = 1.1 * dt_s + 1.5  # ships <= 0.8 px/s plus centroid slack

    H, W = y_now.shape
    raw_marks = []

    for cx_n, cy_n, x0, y0, x1, y1, area_n in icons_now:
        # Overlapping friendly ships: if two green icons merge into one oversized blob
        # (area > max_overlap_area, or > 14 px wide/tall), their relative motion breaks
        # single-shift registration and creates false edges—skip or tighten strictly.
        if area_n > max_overlap_area or (x1 - x0) > 18 or (y1 - y0) > 18:
            continue

        # Find matching reference green icon within physical ship speed
        best_ref = None
        best_dist = max_ship_travel_px + 1e-6
        for cx_r, cy_r, _, _, _, _, area_r in icons_ref:
            if area_r > max_overlap_area:
                continue
            d = math.hypot(cx_n - cx_r, cy_n - cy_r)
            if d <= max_ship_travel_px and d < best_dist:
                best_dist = d
                best_ref = (cx_r, cy_r)

        if best_ref is None:
            continue

        cx_r, cy_r = best_ref
        dx, dy, fit_err = _align_patch_subpixel(
            y_ref, cx_r, cy_r, y_now, x0, y0, x1, y1, max_shift_px=max_ship_travel_px
        )
        # If the icon rotated rapidly or merged with another icon mid-step, residual is high -> skip
        if dx is None or fit_err > 14.0:
            continue

        yy_cur, xx_cur = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        map_x = xx_cur - dx
        map_y = yy_cur - dy

        y_ref_aligned = cv2.remap(
            y_ref, map_x, map_y, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE
        )
        w_ref_aligned = cv2.remap(
            w_ref, map_x, map_y, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE
        )

        y_cur_patch = y_now[y0:y1, x0:x1]
        w_cur_patch = w_now[y0:y1, x0:x1]

        # Local green icon mask + 2 px border inside this ROI
        g_local = cv2.dilate(
            g_now[y0:y1, x0:x1].astype(np.uint8), np.ones((5, 5), np.uint8)
        ) > 0

        # In the icon's own registered frame, hull edges and dark class stripes cancel:
        # only a newly arrived red torpedo produces a localized luma drop + redward chroma shift.
        luma_drop = y_ref_aligned - y_cur_patch
        warm_shift = w_cur_patch - w_ref_aligned

        cand = (
            g_local
            & (
                ((luma_drop >= 24.0) & (warm_shift >= 12.0))
                | ((luma_drop >= 38.0) & (w_cur_patch >= -30.0) & (warm_shift >= 5.0))
            )
        ).astype(np.uint8)

        if land is not None:
            cand[land[y0:y1, x0:x1]] = 0

        n_c, lbl_c, st_c, _ = cv2.connectedComponentsWithStats(cand, connectivity=8)
        for k in range(1, n_c):
            bx, by, bw, bh, barea = st_c[k]
            if not (2 <= barea <= 26 and bw <= 8 and bh <= 8):
                continue
            if barea >= 5 and (max(bw, bh) / float(min(bw, bh))) >= 3.2:
                continue

            comp = (lbl_c[by : by + bh, bx : bx + bw] == k).astype(np.float64)
            weights = comp * np.maximum(
                1.0,
                luma_drop[by : by + bh, bx : bx + bw].astype(np.float64)
                + np.maximum(0.0, warm_shift[by : by + bh, bx : bx + bw].astype(np.float64)),
            )
            tot = weights.sum()
            if tot <= 0.0:
                continue

            mx = x0 + bx + (weights.sum(axis=0) * np.arange(bw)).sum() / tot
            my = y0 + by + (weights.sum(axis=1) * np.arange(bh)).sum() / tot
            raw_marks.append((float(mx), float(my)))

    # Deduplicate marks within 2.0 px when two nearby icon ROIs overlap slightly
    deduped = []
    for pt in raw_marks:
        if all(math.hypot(pt[0] - q[0], pt[1] - q[1]) > 2.0 for q in deduped):
            deduped.append(pt)

    return deduped

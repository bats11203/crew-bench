import math
import cv2
import numpy as np


def _luma_and_warmth(mp):
    """Full-resolution luma Y and redward chroma (R - B)."""
    b, g, r = cv2.split(mp)
    b_i = b.astype(np.int16)
    g_i = g.astype(np.int16)
    r_i = r.astype(np.int16)
    y = (0.114 * b_i + 0.587 * g_i + 0.299 * r_i).astype(np.float32)
    warmth = (r_i - b_i).astype(np.float32)
    return y, warmth


def confirm_on_green(before, now, suspects, land=None, fps=4.0):
    """Confirm candidate marks on/beside green icons by local annular sub-pixel
    registration around each suspect (leaving the central 5x5 torpedo zone out of
    the fit), without relying on connected-component icon boxes.

    Parameters
    ----------
    before : list of np.ndarray
        Last up to 10 minimap BGR frames (oldest -> newest, at `fps` = 4.0 Hz).
    now : np.ndarray
        Current 343x343x3 BGR minimap frame.
    suspects : list of (float, float)
        Candidate (x, y) marks from Message 14's changed_on_green(before, now, land).
    land : np.ndarray of bool or None
        Optional 343x343 land mask.
    fps : float
        Frame rate (default 4.0 Hz).

    Returns
    -------
    list of (float, float)
        Confirmed (x, y) torpedo marks that remain darker and warmer than the
        aligned background/icon ring.
    """
    if not suspects or now is None or not before or len(before) < 2:
        return []

    y_now, w_now = _luma_and_warmth(now)
    H, W = y_now.shape

    # Match Message 14's lookback window (before[-4:-1]) so the reference frame is
    # 0.50 to 0.75 s earlier (icon moves <= 0.6 px; torpedo moves 1.0 to 2.0 px).
    ref_frames = before[-4:-1] if len(before) >= 4 else before[:-1]
    if not ref_frames:
        return []

    # Use the middle frame of ref_frames (~0.50 s back, lag = 2 frames at 4 FPS)
    # as primary alignment target; also keep all ref frames to pick the best-matching
    # clean pre-torpedo background if one frame had noise.
    ref_data = []
    for idx_from_end, frm in enumerate(reversed(ref_frames), start=1):
        yr, wr = _luma_and_warmth(frm)
        lag_frames = idx_from_end + 1  # before[-2] is 2 frames back, before[-3] is 3, etc.
        max_shift = min(1.5, 0.95 * (lag_frames / float(fps)) + 0.35)
        ref_data.append((yr, wr, max_shift))

    # Precompute 13x13 window offsets (radius = 6) and annular ring mask (exclude middle 5x5)
    R = 6
    SIZE = 2 * R + 1  # 13
    yy_rel, xx_rel = np.mgrid[-R : R + 1, -R : R + 1].astype(np.float32)
    ring_mask = (np.abs(yy_rel) > 2.0) | (np.abs(xx_rel) > 2.0)  # 169 - 25 = 144 ring pixels
    ring_idx = np.where(ring_mask.ravel())[0]

    # Precompute 25-step sub-pixel shift grid:
    # 9 coarse steps at 0.45 px + 16 fine steps at 0.15 px around best coarse -> fast (< 0.3 ms/suspect)
    coarse_offsets = [
        (dx, dy)
        for dy in (-0.9, -0.45, 0.0, 0.45, 0.9)
        for dx in (-0.9, -0.45, 0.0, 0.45, 0.9)
    ]
    fine_offsets = [
        (dx, dy)
        for dy in (-0.30, -0.15, 0.0, 0.15, 0.30)
        for dx in (-0.30, -0.15, 0.0, 0.15, 0.30)
        if not (dx == 0.0 and dy == 0.0)
    ]

    confirmed = []

    for sx, sy in suspects:
        cx = int(round(float(sx)))
        cy = int(round(float(sy)))

        # Keep 13x13 window inside valid bilinear interpolation bounds [1 .. W-2, 1 .. H-2]
        if cx < R + 1 or cx >= W - R - 1 or cy < R + 1 or cy >= H - R - 1:
            continue

        x0, x1 = cx - R, cx + R + 1
        y0, y1 = cy - R, cy + R + 1

        y_cur_win = y_now[y0:y1, x0:x1]
        w_cur_win = w_now[y0:y1, x0:x1]
        cur_ring = y_cur_win.ravel()[ring_idx]

        # Exclude land pixels from ring fit if land mask is provided
        if land is not None:
            land_ring = land[y0:y1, x0:x1].ravel()[ring_idx]
            valid_ring = ~land_ring
            if int(valid_ring.sum()) < 40:
                continue
        else:
            valid_ring = None

        base_x = xx_rel + float(cx)
        base_y = yy_rel + float(cy)

        # Evaluate across the short lookback frames and take the reference frame
        # that aligns the surrounding 13x13 ring cleanly while exposing the center change
        passed_any_ref = False

        for y_ref, w_ref, max_shift in ref_data:
            # 1. Coarse sub-pixel search on the outer ring (144 pixels, center 5x5 excluded)
            best_err = 1e18
            best_dx = 0.0
            best_dy = 0.0

            for dx, dy in coarse_offsets:
                if abs(dx) > max_shift or abs(dy) > max_shift:
                    continue
                warped = cv2.remap(
                    y_ref,
                    base_x - dx,
                    base_y - dy,
                    interpolation=cv2.INTER_LINEAR,
                    borderMode=cv2.BORDER_REPLICATE,
                )
                ref_ring = warped.ravel()[ring_idx]
                diff = np.abs(ref_ring - cur_ring)
                err = float(diff[valid_ring].mean()) if valid_ring is not None else float(diff.mean())
                if err < best_err:
                    best_err = err
                    best_dx = dx
                    best_dy = dy

            # 2. Fine 0.15-px refinement around best coarse shift
            for ddx, ddy in fine_offsets:
                dx = best_dx + ddx
                dy = best_dy + ddy
                if abs(dx) > max_shift or abs(dy) > max_shift:
                    continue
                warped = cv2.remap(
                    y_ref,
                    base_x - dx,
                    base_y - dy,
                    interpolation=cv2.INTER_LINEAR,
                    borderMode=cv2.BORDER_REPLICATE,
                )
                ref_ring = warped.ravel()[ring_idx]
                diff = np.abs(ref_ring - cur_ring)
                err = float(diff[valid_ring].mean()) if valid_ring is not None else float(diff.mean())
                if err < best_err:
                    best_err = err
                    best_dx = dx
                    best_dy = dy

            # Ring must align cleanly (if the outer ring itself has > 16 luma residual,
            # two icons or a name label collided unpredictably in the ring)
            if best_err > 16.0:
                continue

            # 3. Warp full 13x13 luma and warmth using the ring-fitted sub-pixel shift
            y_ref_aligned = cv2.remap(
                y_ref,
                base_x - best_dx,
                base_y - best_dy,
                interpolation=cv2.INTER_LINEAR,
                borderMode=cv2.BORDER_REPLICATE,
            )
            w_ref_aligned = cv2.remap(
                w_ref,
                base_x - best_dx,
                base_y - best_dy,
                interpolation=cv2.INTER_LINEAR,
                borderMode=cv2.BORDER_REPLICATE,
            )

            # Inspect the central 5x5 core (indices 4..9 in the 13x13 window)
            c_y_drop = y_ref_aligned[4:9, 4:9] - y_cur_win[4:9, 4:9]
            c_w_shift = w_cur_win[4:9, 4:9] - w_ref_aligned[4:9, 4:9]
            c_w_now = w_cur_win[4:9, 4:9]

            # Require a compact cluster of >= 2 pixels in the middle 5x5 that are
            # clearly darker AND warmer than the shifted earlier patch, and stronger
            # than the residual ring noise.
            hit_pixels = (
                ((c_y_drop >= max(22.0, best_err * 1.8)) & (c_w_shift >= 11.0))
                | ((c_y_drop >= max(34.0, best_err * 2.2)) & (c_w_now >= -28.0) & (c_w_shift >= 5.0))
            )

            if int(hit_pixels.sum()) >= 2:
                # Refine sub-pixel center using the confirmed core pixels
                wy, wx = np.mgrid[0:5, 0:5].astype(np.float64)
                score = hit_pixels.astype(np.float64) * np.maximum(
                    1.0, c_y_drop.astype(np.float64) + np.maximum(0.0, c_w_shift.astype(np.float64))
                )
                tot = score.sum()
                rx = float(cx - 2) + (score * wx).sum() / tot
                ry = float(cy - 2) + (score * wy).sum() / tot
                confirmed.append((rx, ry))
                passed_any_ref = True
                break

        if passed_any_ref:
            continue

    # Deduplicate any confirmed points within 2.0 px
    out = []
    for pt in confirmed:
        if all(math.hypot(pt[0] - q[0], pt[1] - q[1]) > 2.0 for q in out):
            out.append(pt)
    return out

import cv2
import numpy as np


def icons(mp, land=None):
    """Find the centre (x, y) of every red ship icon on the 343x343 BGR minimap.

    Handles all physical constraints:
    - Solid arrow/class shapes 7 to 10 px long with dark internal class stripes
      and strong red near BGR=(45, 55, 190).
    - Thin capital ship names (~6 px tall, muted red near BGR=(75, 75, 170))
      sitting 1 to 3 px directly below the icon.
    - Hollow white last-known-position ship icons (excluded by chroma/saturation).
    - Red capture points (small flag inside a large diamond/square frame, excluded
      by hollow-frame / span / border-ring checks).
    - Touching ship icons (split by local distance-transform peak watershed).
    """
    b, g, r = cv2.split(mp)
    b_i = b.astype(np.int16)
    g_i = g.astype(np.int16)
    r_i = r.astype(np.int16)

    # 1. Strong red mask: excludes hollow white last-seen icons (high B & G)
    #    and muted background terrain while keeping anti-aliased arrow edges.
    red_excess = r_i - np.maximum(b_i, g_i)
    raw = ((r_i >= 135) & (red_excess >= 55) & (b_i <= 115)).astype(np.uint8)

    if land is not None:
        raw[land] = 0

    # 2. Bridge dark horizontal class stripes inside an arrow icon (1-px dark gaps)
    #    using vertical closing ONLY (2x1), without bridging horizontally across
    #    letters or bridging the 1-3 px vertical gap to the name below.
    bridged = cv2.morphologyEx(raw, cv2.MORPH_CLOSE, np.ones((2, 1), np.uint8))

    # 3. Distance transform on `bridged`:
    #    - Thin 1-px capital letters have dist <= 1.0 (at most 1 pixel at ~1.41 at 'M'/'W' apex).
    #    - Solid 7-10 px arrow icons have an interior thickness dist >= 1.4 across >= 2 pixels.
    padded = np.pad(bridged, 1, mode="constant", constant_values=0)
    dist = cv2.distanceTransform(padded, cv2.DIST_L2, 5)[1:-1, 1:-1]

    # 2x2 morphological open strips 1-px letter strokes and any 1-px bridge to the name below
    body = cv2.morphologyEx(bridged, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    seeds = (dist >= 1.35).astype(np.uint8) & body

    n_b, lbl_b, stats_b, _ = cv2.connectedComponentsWithStats(body, connectivity=8)
    centres = []

    for i in range(1, n_b):
        x, y, w, h, area = stats_b[i]
        comp_mask = lbl_b[y : y + h, x : x + w] == i
        comp_seeds = seeds[y : y + h, x : x + w] & comp_mask
        seed_count = int(comp_seeds.sum())

        # Must have >= 2 thick interior pixels (drops all thin capital letters & thick letter corners)
        if seed_count < 2:
            continue

        # Minimum physical size of a 7-10 px ship icon after 2x2 open
        if max(w, h) < 5 or min(w, h) < 3 or area < 14:
            continue

        # Reject red capture-point diamond/square frames:
        # A cap point is either a large hollow diamond/square (w >= 15 or h >= 15 with low fill)
        # or a small central flag surrounded by a red diamond/square ring ~16-26 px wide.
        if (w >= 15 or h >= 15) and (area / float(w * h)) < 0.35:
            continue
        if _is_inside_cap_frame(raw, x, y, w, h):
            continue

        # 4. Split touching icons:
        #    A single 7-10 px icon has area <= 75 and max(w, h) <= 13.
        #    If two or more icons touch (area > 75 or max(w, h) > 13), find local peaks
        #    in the smoothed distance transform (>= 5 px apart) and partition pixels
        #    to their nearest peak.
        if area > 75 or max(w, h) > 13:
            sub_dist = dist[y : y + h, x : x + w] * comp_mask
            peaks = _find_icon_peaks(sub_dist, min_sep=5.0)
            if len(peaks) >= 2:
                yy_grid, xx_grid = np.mgrid[0:h, 0:w]
                # Assign every foreground pixel in comp_mask to closest peak
                dists_to_peaks = [
                    (xx_grid - px) ** 2 + (yy_grid - py) ** 2 for (px, py) in peaks
                ]
                owner = np.argmin(np.stack(dists_to_peaks, axis=0), axis=0)
                sub_red = np.maximum(1.0, red_excess[y : y + h, x : x + w].astype(np.float64))
                for p_idx in range(len(peaks)):
                    part = comp_mask & (owner == p_idx)
                    if int(part.sum()) < 12:
                        continue
                    w_part = part * sub_red
                    tot = w_part.sum()
                    if tot > 0.0:
                        cx = x + (w_part.sum(axis=0) * np.arange(w)).sum() / tot
                        cy = y + (w_part.sum(axis=1) * np.arange(h)).sum() / tot
                        centres.append((float(cx), float(cy)))
                continue

        # Single isolated ship icon centroid weighted by redness excess
        weights = comp_mask * np.maximum(1.0, red_excess[y : y + h, x : x + w].astype(np.float64))
        tot = weights.sum()
        if tot <= 0.0:
            continue
        cx = x + (weights.sum(axis=0) * np.arange(w)).sum() / tot
        cy = y + (weights.sum(axis=1) * np.arange(h)).sum() / tot
        centres.append((float(cx), float(cy)))

    centres.sort(key=lambda pt: (round(pt[1], 1), round(pt[0], 1)))
    return centres


def _is_inside_cap_frame(raw_mask, x, y, w, h):
    """Detect if a small central red flag sits inside a red capture-point diamond/square ring."""
    # Only small flag-like blobs (<= 9x9 px) can be the inner flag of a cap point
    if w > 9 or h > 9:
        return False

    H, W = raw_mask.shape
    cx = int(round(x + w * 0.5))
    cy = int(round(y + h * 0.5))

    # A red capture-point diamond/square border sits ~7 to 13 px out on all 4 cardinal sides
    # while leaving a clear water gap (3..6 px out) between the flag and the outer frame.
    ring_hits = 0
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        # Check that there is a gap just outside the flag (r = 5..6 px from center)
        gx, gy = cx + dx * 5, cy + dy * 5
        if not (0 <= gx < W and 0 <= gy < H) or raw_mask[gy, gx] != 0:
            continue
        # Check for the outer red border line at r = 8..13 px from center
        found_border = False
        for r_step in range(8, 14):
            bx, by = cx + dx * r_step, cy + dy * r_step
            if 0 <= bx < W and 0 <= by < H and raw_mask[by, bx] > 0:
                found_border = True
                break
        if found_border:
            ring_hits += 1

    return ring_hits >= 3


def _find_icon_peaks(sub_dist, min_sep=5.0):
    """Find local distance-transform maxima at least `min_sep` px apart to split touching icons."""
    # 5x5 maximum filter finds local thickness centers of touching 7-10 px arrows
    dil = cv2.dilate(sub_dist, np.ones((5, 5), np.uint8))
    is_peak = (sub_dist >= 1.45) & (sub_dist >= dil - 1e-5)
    ys, xs = np.where(is_peak)
    if len(xs) == 0:
        return []

    # Sort peaks strongest first and apply non-maximum suppression at min_sep
    order = np.argsort(-sub_dist[ys, xs])
    peaks = []
    for idx in order:
        px, py = float(xs[idx]), float(ys[idx])
        if all((px - qx) ** 2 + (py - qy) ** 2 >= min_sep * min_sep for qx, qy in peaks):
            peaks.append((px, py))
    return peaks

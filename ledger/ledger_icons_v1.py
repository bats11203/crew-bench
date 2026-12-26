import cv2
import numpy as np


def icons(mp, land=None):
    """Find the centre (x, y) of every red ship icon on the 343x343 BGR minimap.

    Physical layout:
    - Ship icons: solid arrow/class shapes 7 to 10 px across, strong red near
      BGR=(45, 55, 190), sitting 1 to 3 px ABOVE their name label.
    - Ship names: thin capital letters ~6 px tall, muted red near BGR=(75, 75, 170),
      arranged in horizontal strings below the icon.
    - Do NOT use 1x9 horizontal dilation on the combined mask (that bridges the
      1-3 px vertical gap between an icon and its name and wipes both).
    """
    b, g, r = cv2.split(mp)
    b_i = b.astype(np.int16)
    g_i = g.astype(np.int16)
    r_i = r.astype(np.int16)

    # 1. Color mask covering both capture-card compressed icons (B45 G55 R190)
    #    and dimmed/anti-aliased edge pixels without letting pale pink/orange pass.
    red_excess = r_i - np.maximum(b_i, g_i)
    raw = ((r_i >= 135) & (red_excess >= 55) & (b_i <= 115)).astype(np.uint8)

    # Optional: ship icons sit on water, never deep inside land
    if land is not None:
        raw[land] = 0

    # 2. Local thickness via distance transform:
    #    Thin capital letter strokes are 1 px wide (dist <= 1.0).
    #    A solid 7-10 px arrow icon has an interior core >= 2.5-4 px thick (dist >= 1.4).
    #    Pad by 1 px so icons touching the minimap border still get true interior distance.
    padded = np.pad(raw, 1, mode="constant", constant_values=0)
    dist = cv2.distanceTransform(padded, cv2.DIST_L2, 5)[1:-1, 1:-1]

    # Seeds: pixels strictly inside a thick solid shape (eliminates all 1-px letter strokes)
    seeds = (dist >= 1.35).astype(np.uint8)

    # 3. Reconstruct only the connected components of `raw` that contain a thick seed,
    #    cutting any 1-px vertical bridge to a name label below via a 2x2 morphological open.
    #    A 2x2 open preserves 7-10 px solid arrows while severing single-pixel bridges to text.
    body = cv2.morphologyEx(raw, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))

    n_b, lbl_b, stats_b, _ = cv2.connectedComponentsWithStats(body, connectivity=8)
    centres = []

    for i in range(1, n_b):
        x, y, w, h, area = stats_b[i]
        comp_mask = lbl_b[y : y + h, x : x + w] == i

        # Must contain at least 2 thick interior pixels (rejects thick letter junctions like 'M'/'W'/'N')
        if int((seeds[y : y + h, x : x + w] & comp_mask).sum()) < 2:
            continue

        # Physical size of a 7-10 px ship icon after 2x2 open:
        # span between 5 and 13 px, area between 14 and 75 px
        max_dim = max(w, h)
        min_dim = min(w, h)
        if not (5 <= max_dim <= 13 and 3 <= min_dim <= 12):
            continue
        if not (14 <= area <= 75):
            continue

        # Reject horizontal text remnants (names are wide and flat; icons are compact)
        if w >= 12 and (w / max(1.0, float(h))) >= 2.0:
            continue

        # Weight centroid by redness excess so dark class stripes inside the icon
        # do not pull the center off-axis
        weights = comp_mask * np.maximum(1.0, red_excess[y : y + h, x : x + w].astype(np.float64))
        tot = weights.sum()
        if tot <= 0.0:
            continue

        cx = x + (weights.sum(axis=0) * np.arange(w)).sum() / tot
        cy = y + (weights.sum(axis=1) * np.arange(h)).sum() / tot
        centres.append((float(cx), float(cy)))

    # Sort top-to-bottom, left-to-right for deterministic output
    centres.sort(key=lambda pt: (round(pt[1], 1), round(pt[0], 1)))
    return centres

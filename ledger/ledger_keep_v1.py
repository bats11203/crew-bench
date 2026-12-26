import math


def keep_ships(
    marks,
    history,
    dy_min=6.0,
    dy_max=14.0,
    dx_max=25.0,
    min_history_frames=3,
    match_gate_px=2.2,
    rel_jitter_max=1.35,
):
    """Filter bright ship-name remnants sitting below real red ship icons while
    preserving two genuine ships sailing one above the other.

    Parameters
    ----------
    marks : list of (x, y, score)
        Candidate red marks from the 7-px round disc detector on the current frame.
    history : list of list of (x, y, score)
        Past frames' marks (oldest -> newest, 4 FPS). Caller appends current marks
        after or before calling; if history[-1] equals current marks, it is skipped.
    dy_min, dy_max : float
        Vertical offset range (y_child - y_parent in px) where a ship's name sits
        below its icon (6.0 to 14.0 px).
    dx_max : float
        Horizontal offset limit (|x_child - x_parent| <= 25.0 px).
    min_history_frames : int
        Minimum prior frames (e.g., 3 frames = 0.75 s at 4 FPS) required to prove
        rigid co-movement before dropping a lower mark as a name label.
    match_gate_px : float
        Max per-frame step (px) when tracing a mark backward across 0.25 s frames
        (ships move <= ~0.35 px/frame, so 2.2 px absorbs sub-pixel disc jitter).
    rel_jitter_max : float
        Max allowed spread (px) in the relative offset (dx, dy) between parent and
        child across the traced history. A ship's HUD name is locked to its icon
        (spread <= ~1.35 px), whereas two real ships drift or turn independently.

    Returns
    -------
    list of (x, y, score)
        Filtered ship icon marks.
    """
    if not marks:
        return []

    cur = [(float(x), float(y), float(s)) for x, y, s in marks]
    past = [
        [(float(x), float(y), float(s)) for x, y, s in frame]
        for frame in (history or [])
        if frame
    ]
    # Avoid duplicating the current frame if the caller already appended it to history
    if past and len(past[-1]) == len(cur) and all(
        abs(a[0] - b[0]) < 1e-4 and abs(a[1] - b[1]) < 1e-4
        for a, b in zip(past[-1], cur)
    ):
        past = past[:-1]

    # Need enough history to distinguish a rigidly attached name from two ships
    if len(past) < min_history_frames:
        return list(marks)

    # Trace each current mark backward through recent frames (up to last 8 frames = 2.0 s)
    window = past[-8:]
    traces = {}
    for idx, (cx, cy, cs) in enumerate(cur):
        pts = [(len(window), cx, cy)]
        qx, qy = cx, cy
        for f_idx in range(len(window) - 1, -1, -1):
            best_j = None
            best_d = match_gate_px + 1e-6
            for j, (px, py, _) in enumerate(window[f_idx]):
                d = math.hypot(px - qx, py - qy)
                if d <= match_gate_px and d < best_d:
                    best_d = d
                    best_j = j
            if best_j is None:
                break
            qx, qy = window[f_idx][best_j][0], window[f_idx][best_j][1]
            pts.append((f_idx, qx, qy))
        traces[idx] = {f_i: (px, py) for f_i, px, py in pts}

    drop = set()

    for j, (cx, cy, c_score) in enumerate(cur):
        tr_child = traces[j]
        if len(tr_child) < (min_history_frames + 1):
            continue

        for i, (px, py, p_score) in enumerate(cur):
            if i == j:
                continue

            # 1. Parent must be strictly stronger than the name remnant below it
            #    (real ship icons score 101..137; bright letters sit near 95..108)
            if p_score <= c_score + 4.0:
                continue

            # 2. Geometric layout: parent stands 6..14 px ABOVE child, within +-25 px laterally
            dy_now = cy - py
            dx_now = cx - px
            if not (dy_min <= dy_now <= dy_max and abs(dx_now) <= dx_max):
                continue

            # 3. Rigid co-movement check across shared historical frames:
            #    A ship name is painted at a fixed screen offset from its icon, so
            #    (dx_t, dy_t) stays constant within +-1.35 px across frames, even when
            #    the ship turns, accelerates, or sails diagonally.
            tr_parent = traces[i]
            common_frames = sorted(set(tr_child.keys()) & set(tr_parent.keys()))
            if len(common_frames) < (min_history_frames + 1):
                continue

            dxs = [tr_child[f][0] - tr_parent[f][0] for f in common_frames]
            dys = [tr_child[f][1] - tr_parent[f][1] for f in common_frames]
            span_x = max(dxs) - min(dxs)
            span_y = max(dys) - min(dys)

            if span_x <= rel_jitter_max and span_y <= rel_jitter_max:
                drop.add(j)
                break

    return [marks[k] for k in range(len(marks)) if k not in drop]

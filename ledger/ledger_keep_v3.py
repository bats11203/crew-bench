import math
import cv2
import numpy as np


def _drift_limit_px(span_s):
    """Allowed mean-offset drift (px) over shared observation span_s."""
    if span_s < 2.0:
        return 0.45
    if span_s <= 5.0:
        return 0.45 + 0.10 * (span_s - 2.0) / 3.0  # 0.45 px at 2 s -> 0.55 px at 5 s
    return min(0.85, 0.55 + 0.25 * (span_s - 5.0) / 5.0)  # 0.55 px at 5 s -> 0.80 px at 10 s


def keep_ships(
    marks,
    history,
    fps=4.0,
    dy_min=6.0,
    dy_max=14.0,
    dx_max=25.0,
    min_shared_s=1.5,
    max_lookback_s=10.0,
    match_gate_px=2.2,
):
    """Drop ship-name marks below stronger icons using first-2s vs last-2s mean drift."""
    if not marks:
        return []

    cur = [(float(x), float(y), float(s)) for x, y, s in marks]
    past = [
        [(float(x), float(y), float(s)) for x, y, s in frame]
        for frame in (history or [])
        if frame
    ]
    if past and len(past[-1]) == len(cur) and all(
        abs(a[0] - b[0]) < 1e-4 and abs(a[1] - b[1]) < 1e-4
        for a, b in zip(past[-1], cur)
    ):
        past = past[:-1]

    max_frames = max(4, int(round(max_lookback_s * fps)))
    window = past[-max_frames:]
    min_frames = max(3, int(round(min_shared_s * fps)) + 1)
    if len(window) + 1 < min_frames:
        return list(marks)

    traces = {}
    for idx, (cx, cy, _) in enumerate(cur):
        pts = [(len(window), cx, cy)]
        qx, qy = cx, cy
        for f_idx in range(len(window) - 1, -1, -1):
            best_j, best_d = None, match_gate_px + 1e-6
            for j, (px, py, _) in enumerate(window[f_idx]):
                d = math.hypot(px - qx, py - qy)
                if d <= match_gate_px and d < best_d:
                    best_d, best_j = d, j
            if best_j is None:
                break
            qx, qy = window[f_idx][best_j][0], window[f_idx][best_j][1]
            pts.append((f_idx, qx, qy))
        traces[idx] = {fi: (px, py) for fi, px, py in pts}

    win_n = max(2, int(round(2.0 * fps)))  # 8 frames = 2.0 s at 4 FPS
    drop = set()

    for j, (cx, cy, c_score) in enumerate(cur):
        tr_c = traces[j]
        if len(tr_c) < min_frames:
            continue
        for i, (px, py, p_score) in enumerate(cur):
            if i == j or p_score <= c_score + 4.0:
                continue
            if not (dy_min <= (cy - py) <= dy_max and abs(cx - px) <= dx_max):
                continue

            shared = sorted(set(tr_c.keys()) & set(traces[i].keys()))
            if len(shared) < min_frames:
                continue

            span_s = (shared[-1] - shared[0]) / float(fps)
            offsets = [
                (tr_c[f][0] - traces[i][f][0], tr_c[f][1] - traces[i][f][1])
                for f in shared
            ]
            k = min(win_n, max(2, len(offsets) // 2))
            first_dx = sum(o[0] for o in offsets[:k]) / k
            first_dy = sum(o[1] for o in offsets[:k]) / k
            last_dx = sum(o[0] for o in offsets[-k:]) / k
            last_dy = sum(o[1] for o in offsets[-k:]) / k

            drift_px = math.hypot(last_dx - first_dx, last_dy - first_dy)
            if drift_px <= _drift_limit_px(span_s):
                drop.add(j)
                break

    return [marks[k] for k in range(len(marks)) if k not in drop]


class RedShips:
    """Tracks red ship icons with persistent numeric IDs across 90 s."""

    def __init__(self, mpp=122.4, max_speed_mps=101.0, keep_s=90.0, max_dark_s=35.0):
        self.mpp = float(mpp)
        self.max_speed_mps = float(max_speed_mps)
        self.keep_s = float(keep_s)
        self.max_dark_s = float(max_dark_s)
        self.next_id = 1
        self.tracks = []  # list of {'id': int, 'pts': [(t, x, y), ...]}

    def update(self, dets, now):
        """Associate current icon detections [(x, y), ...] into numbered tracks."""
        if not math.isfinite(now):
            return [dict(id=tr["id"], pts=list(tr["pts"])) for tr in self.tracks]

        cutoff = now - self.keep_s
        self.tracks = [
            {"id": tr["id"], "pts": [p for p in tr["pts"] if p[0] >= cutoff]}
            for tr in self.tracks
            if any(p[0] >= cutoff for p in tr["pts"])
        ]

        max_px_s = self.max_speed_mps / max(1.0, self.mpp)
        pairs = []
        for ti, tr in enumerate(self.tracks):
            t_last, x_last, y_last = tr["pts"][-1]
            dt = now - t_last
            if dt <= 0.0 or dt > self.max_dark_s:
                continue
            gate = max_px_s * dt + 2.5
            for di, pt in enumerate(dets or []):
                dx, dy = float(pt[0]), float(pt[1])
                d = math.hypot(dx - x_last, dy - y_last)
                if d <= gate:
                    pairs.append((d + 0.15 * dt, ti, di, dx, dy))

        pairs.sort(key=lambda item: item[0])
        used_t, used_d = set(), set()
        for _, ti, di, dx, dy in pairs:
            if ti in used_t or di in used_d:
                continue
            used_t.add(ti)
            used_d.add(di)
            self.tracks[ti]["pts"].append((float(now), dx, dy))

        for di, pt in enumerate(dets or []):
            if di not in used_d:
                self.tracks.append({"id": self.next_id, "pts": [(float(now), float(pt[0]), float(pt[1]))]})
                self.next_id += 1

        return [dict(id=tr["id"], pts=list(tr["pts"])) for tr in self.tracks]

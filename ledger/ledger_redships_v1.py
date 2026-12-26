import math
import cv2
import numpy as np

class RedShips:
    """Tracks enemy (red) ship icons on the 343x343 BGR minimap across 90 s,
    including re-association after going dark.

    Filters out:
    - Ship names (wide horizontal text runs via 1x9 dilation aspect/width check)
    - Capture circles (large bounding boxes / thin hollow arcs)
    - Torpedo dots/smears (small blobs < 18 px area)
    """

    def __init__(
        self,
        mpp=122.4,
        max_speed_mps=101.0,
        keep_s=90.0,
        min_area=18,
        max_area=55,
        max_dark_s=35.0,
    ):
        self.mpp = float(mpp)
        self.max_speed_mps = float(max_speed_mps)
        self.keep_s = float(keep_s)
        self.min_area = int(min_area)
        self.max_area = int(max_area)
        self.max_dark_s = float(max_dark_s)
        self.tracks = []  # list of [(t, x, y), ...]

    def _detect_icons(self, mp, land=None):
        """Extract centroids (x, y) of solid red ship icons (20..45 px area)."""
        y, cr, cb = cv2.split(cv2.cvtColor(mp, cv2.COLOR_BGR2YCrCb))
        # Local brightness lift isolates bright HUD/icon red against water/terrain
        tophat = cv2.morphologyEx(y, cv2.MORPH_TOPHAT, np.ones((13, 13), np.uint8))

        # Strong red near BGR=(50, 50, 167) -> high Cr-Cb chroma + local brightness lift
        chroma = cr.astype(np.int16) - cb.astype(np.int16)
        mask = ((tophat >= 12) & (chroma >= 14)).astype(np.uint8)

        # Ships do not sit on land (keep 1-px shoreline tolerance via unaltered land mask)
        if land is not None:
            mask[land] = 0

        # 1. Wipe horizontal ship-name text strings (same proven 1x9 run filter)
        wide = cv2.dilate(mask, np.ones((1, 9), np.uint8))
        n_w, lbl_w, st_w, _ = cv2.connectedComponentsWithStats(wide, connectivity=8)
        for i in range(1, n_w):
            w_box = st_w[i][cv2.CC_STAT_WIDTH]
            h_box = st_w[i][cv2.CC_STAT_HEIGHT]
            if w_box >= 14 and (w_box / max(1, h_box)) >= 2.1:
                mask[lbl_w == i] = 0

        # 2. Extract compact icon blobs (20..45 px area, rejecting small torpedoes & huge cap rings)
        n, lbl, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
        icons = []
        for i in range(1, n):
            x, yy, w, h, area = stats[i]
            if not (self.min_area <= area <= self.max_area):
                continue
            if w < 4 or h < 4 or w > 12 or h > 12:
                continue
            # Fill density rejects hollow capture-circle arcs (ship triangles/diamonds fill > 38%)
            fill = area / float(w * h)
            if fill < 0.38:
                continue

            sub = (lbl[yy : yy + h, x : x + w] == i) * tophat[yy : yy + h, x : x + w].astype(np.float64)
            tot = sub.sum()
            if tot <= 0.0:
                continue
            cx = x + (sub.sum(axis=0) * np.arange(w)).sum() / tot
            cy = yy + (sub.sum(axis=1) * np.arange(h)).sum() / tot
            icons.append((float(cx), float(cy)))

        return icons

    def _predict_pos(self, tr, now):
        """Predict (px, py) at `now` using recent velocity over the last <= 4 s."""
        t_last, x_last, y_last = tr[-1]
        dt = now - t_last
        if len(tr) < 2 or dt <= 0.0:
            return x_last, y_last

        # Use a point ~1.5 to 4.0 s back for a clean heading vector without jitter
        ref = tr[0]
        for pt in reversed(tr[:-1]):
            if (t_last - pt[0]) >= 1.5:
                ref = pt
                break
        span = t_last - ref[0]
        if span < 0.5:
            return x_last, y_last

        vx = (x_last - ref[1]) / span
        vy = (y_last - ref[2]) / span
        # Dampen velocity extrapolation slightly when a ship has been dark > 6 s
        damp = 1.0 if dt <= 6.0 else max(0.35, 6.0 / dt)
        return x_last + vx * dt * damp, y_last + vy * dt * damp

    def update(self, mp, land, now):
        if not math.isfinite(now):
            return [list(tr) for tr in self.tracks]

        # 1. Trim points older than 90 s and drop empty tracks
        cutoff = now - self.keep_s
        trimmed = []
        for tr in self.tracks:
            kept = [pt for pt in tr if pt[0] >= cutoff]
            if kept:
                trimmed.append(kept)
        self.tracks = trimmed

        dets = self._detect_icons(mp, land)
        if not dets:
            return [list(tr) for tr in self.tracks]

        # 2. Build all valid (cost, track_idx, det_idx) pairs within physical ship speed
        max_px_s = self.max_speed_mps / max(1.0, self.mpp)
        pairs = []
        for ti, tr in enumerate(self.tracks):
            t_last, x_last, y_last = tr[-1]
            dt = now - t_last
            if dt <= 0.0 or dt > self.max_dark_s:
                continue

            # Hard physical cap: cannot exceed 101 m/s + 2.5 px centroid slack
            hard_gate = max_px_s * dt + 2.5
            px, py = self._predict_pos(tr, now)

            for di, (dx, dy) in enumerate(dets):
                d_raw = math.hypot(dx - x_last, dy - y_last)
                if d_raw > hard_gate:
                    continue
                d_pred = math.hypot(dx - px, dy - py)
                # Prefer freshly seen tracks slightly over long-dark tracks
                age_penalty = 0.15 * dt
                pairs.append((d_pred + age_penalty, ti, di))

        pairs.sort(key=lambda item: item[0])
        used_tr = set()
        used_det = set()
        for _, ti, di in pairs:
            if ti in used_tr or di in used_det:
                continue
            used_tr.add(ti)
            used_det.add(di)
            self.tracks[ti].append((float(now), dets[di][0], dets[di][1]))

        # 3. Start new tracks for unmatched red ship icons
        for di, (dx, dy) in enumerate(dets):
            if di not in used_det:
                self.tracks.append([(float(now), float(dx), float(dy))])

        return [list(tr) for tr in self.tracks]

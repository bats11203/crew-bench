import math


def _angle_diff_deg(a_deg, b_deg):
    """Shortest signed angular difference (a - b) in [-180, 180)."""
    return ((float(a_deg) - float(b_deg) + 180.0) % 360.0) - 180.0


def _hull_sector(rel_bearing_deg):
    """Map hull-relative bearing (-180..+180 deg, 0=ahead, +right=starboard)
    to a crisp 2-word nautical bearing phrase so the full line stays <= 4 words.
    """
    b = float(rel_bearing_deg)
    ab = abs(b)
    if ab <= 22.5:
        return "ahead"
    if ab >= 157.5:
        return "astern"
    side = "starboard" if b > 0.0 else "port"
    if ab < 67.5:
        return f"{side} bow"
    if ab <= 112.5:
        return side
    return f"{side} quarter"


def _close_threshold_m(ship_class):
    """Return 'close' blind-spot alert range in metres by enemy ship class."""
    cls = str(ship_class or "").strip().lower()
    if cls in ("dd", "destroyer"):
        return 8500.0
    if cls in ("ca", "cl", "cruiser"):
        return 10500.0
    if cls in ("bb", "battleship", "cv", "carrier"):
        return 12500.0
    # Default conservative threshold when class is unknown
    return 10000.0


class Lookout:
    """Blind-spot Lookout officer: calls out visible red ships on the minimap
    that sit within 'close' range AND outside the Captain's camera field of view.

    Rules:
    - Never guesses about hidden ships: only considers ships seen at `now`.
    - Speaks at most one 4-word line per call ('Enemy close, port quarter').
    - Calls each ship once upon entering the close blind spot, and speaks again
      only if it closes by at least `re_alert_drop_m` (default 2,000 m) or
      exits and re-enters the blind spot after a cooldown.
    """

    def __init__(
        self,
        re_alert_drop_m=2500.0,
        gap_s=12.0,
        reach=1.0,
        camera_margin_deg=4.0,
        stale_track_s=90.0,
    ):
        self.re_alert_drop_m = float(re_alert_drop_m);self.gap_s=float(gap_s);self.reach=float(reach);self.last=-1e9
        self.camera_margin_deg = float(camera_margin_deg)
        self.stale_track_s = float(stale_track_s)
        # key -> {'last_alert_dist_m': float, 'last_seen_s': float}
        self.announced = {}

    def _match_ship_key(self, x_px, y_px, track_id, now, mpp):
        """Stable identity for a ship across frames even if track_id is None."""
        if track_id is not None:
            return f"id:{track_id}"

        # Spatial nearest-neighbor match against active announced ships (<= 101 m/s)
        best_key = None
        best_d_m = 1e9
        for key, rec in self.announced.items():
            if not key.startswith("xy:"):
                continue
            dt = max(0.0, now - rec["last_seen_s"])
            if dt > self.stale_track_s:
                continue
            d_m = math.hypot(x_px - rec["x_px"], y_px - rec["y_px"]) * mpp
            max_move_m = 105.0 * dt + 3.0 * mpp
            if d_m <= max_move_m and d_m < best_d_m:
                best_d_m = d_m
                best_key = key

        if best_key is not None:
            return best_key
        return f"xy:{round(x_px, 1)}_{round(y_px, 1)}_{round(now, 2)}"

    def update(self, ships, own, heading, camera, view, mpp, now):
        """Evaluate visible red ships and return (line, urgency_seconds) or None."""
        if not math.isfinite(now) or mpp <= 0.0:
            return None

        # Prune ships not seen for > stale_track_s
        for k in [
            k for k, v in self.announced.items()
            if (now - v["last_seen_s"]) > self.stale_track_s
        ]:
            del self.announced[k]

        ox, oy = float(own[0]), float(own[1])
        half_fov_deg = max(5.0, float(view) * 0.5) + self.camera_margin_deg
        candidates = []

        for idx, item in enumerate(ships or []):
            track_id = None
            ship_class = None

            if isinstance(item, dict):
                pts = item.get("pts") or item.get("p") or []
                if not pts:
                    continue
                t_last, sx, sy = pts[-1]
                track_id = item.get("id")
                ship_class = item.get("class") or item.get("type")
            else:
                # List of (t, x, y) points as returned by RedShips.update()
                if not item:
                    continue
                t_last, sx, sy = item[-1]
                track_id = idx

            # Rule 1: Only ships visible on the minimap RIGHT NOW (never hidden ones)
            if abs(float(now) - float(t_last)) > 0.05:
                continue

            dx_m = (float(sx) - ox) * float(mpp)
            dy_m = (float(sy) - oy) * float(mpp)
            dist_m = math.hypot(dx_m, dy_m)
            if dist_m < 100.0:
                continue

            # Map bearing in degrees (0 = North/-y, 90 = East/+x)
            map_bearing_deg = math.degrees(math.atan2(dx_m, -dy_m)) % 360.0

            # Rule 2: Outside the Captain's camera field of view
            off_cam_deg = abs(_angle_diff_deg(map_bearing_deg, camera))
            if off_cam_deg <= half_fov_deg:
                continue

            # Rule 3: Within class-appropriate 'close' threat range
            thresh_m = _close_threshold_m(ship_class)*self.reach
            if dist_m > thresh_m:
                continue

            key = self._match_ship_key(float(sx), float(sy), track_id, float(now), float(mpp))
            rec = self.announced.get(key)
            if rec is not None:
                rec["last_seen_s"] = float(now)
                rec["x_px"] = float(sx)
                rec["y_px"] = float(sy)
                # Speak again ONLY if it has come much closer (>= 2,000 m closer)
                if dist_m > (rec["last_alert_dist_m"] - self.re_alert_drop_m):
                    continue

            # Hull-relative bearing for spoken direction
            rel_hull_deg = _angle_diff_deg(map_bearing_deg, heading)
            sector = _hull_sector(rel_hull_deg)
            line = f"Enemy close, {sector}"  # strictly 3 or 4 words

            # Urgency in seconds (normalized so closer ships rank higher; >= 8.5 s so
            # Lookout never preempts an active urgent torpedo call)
            urgency_s = max(8.5, (dist_m / thresh_m) * 14.0)
            candidates.append((dist_m / thresh_m, urgency_s, line, key, dist_m, float(sx), float(sy)))

        if not candidates or now-self.last<self.gap_s:
            return None
        self.last=now

        # Pick the most threatening unseen ship (smallest fraction of its class threshold)
        candidates.sort(key=lambda c: c[0])
        _, urgency_s, line, key, dist_m, sx, sy = candidates[0]

        self.announced[key] = {
            "last_alert_dist_m": dist_m,
            "last_seen_s": float(now),
            "x_px": sx,
            "y_px": sy,
        }
        return line, round(urgency_s, 2)


_DEFAULT_LOOKOUT = Lookout()


def lookout(ships, own, heading, camera, view, mpp, now):
    """Stateless-signature wrapper around Lookout.update()."""
    return _DEFAULT_LOOKOUT.update(ships, own, heading, camera, view, mpp, now)

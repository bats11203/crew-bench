import math

def course_from_ship(
    mark,
    reds,
    own,
    mpp,
    now=None,
    max_age_s=6.0,
    max_torp_range_m=16500.0,
    min_dist_m=350.0,
    max_miss_cone_deg=28.0,
    min_confidence=0.65,
):
    """Estimate initial torpedo course at first sight from visible/recent red ships.

    Parameters
    ----------
    mark : tuple (x_px, y_px)
        Newly detected torpedo dot on the minimap.
    reds : list of dicts or tuples
        Red ship sightings on the minimap. Supported forms:
          - dict: {'x': float, 'y': float, 't': float (optional),
                   'vx': float (optional px/s), 'vy': float (optional px/s),
                   'torp_capable': bool (optional, default True)}
          - tuple: (x_px, y_px) or (x_px, y_px, last_seen_s)
    own : tuple (x_px, y_px)
        Own ship minimap coordinates.
    mpp : float
        Meters per minimap pixel.
    now : float or None
        Current timestamp in seconds (required if using ship age/extrapolation).

    Returns
    -------
    tuple (course_rad, confidence) or None
        course_rad: map course in radians (0 = North/+up, pi/2 = East/+right),
                    matching math.atan2(dx, -dy) in run_v3.py.
        confidence: float in [0.0, 1.0]. Returns None if no red ship can
                    reliably account for the torpedo.
    """
    if not reds or mpp <= 0.0:
        return None

    mx, my = float(mark[0]), float(mark[1])
    ox, oy = float(own[0]), float(own[1])

    # Vector from mark to our own ship (used to check whether the ray heads generally our way)
    to_own_x = (ox - mx) * mpp
    to_own_y = (oy - my) * mpp
    dist_to_own_m = math.hypot(to_own_x, to_own_y)
    if dist_to_own_m < 1e-3:
        return None

    candidates = []

    for r in reds:
        if isinstance(r, dict):
            if not r.get("torp_capable", True):
                continue
            rx, ry = float(r["x"]), float(r["y"])
            t_seen = r.get("t", now)
            vx, vy = r.get("vx", 0.0), r.get("vy", 0.0)
        elif len(r) >= 3:
            rx, ry, t_seen = float(r[0]), float(r[1]), float(r[2])
            vx, vy = 0.0, 0.0
        else:
            rx, ry = float(r[0]), float(r[1])
            t_seen = now
            vx, vy = 0.0, 0.0

        age_s = 0.0
        if now is not None and t_seen is not None:
            age_s = now - t_seen
            if age_s < -0.05 or age_s > max_age_s:
                continue

        # Advance last-known ship position slightly if velocity is known;
        # otherwise use last-known position with an age-based uncertainty radius.
        est_rx = rx + vx * max(0.0, age_s)
        est_ry = ry + vy * max(0.0, age_s)

        dx_m = (mx - est_rx) * mpp
        dy_m = (my - est_ry) * mpp
        dist_m = math.hypot(dx_m, dy_m)

        # Must be far enough from the ship icon to resolve bearing cleanly (> 350 m ~ 3-4 px)
        # and within plausible torpedo travel distance.
        if dist_m < min_dist_m or dist_m > max_torp_range_m:
            continue

        # Angular error from minimap quantization (~1.5 px) + ship drift (~12 m/s * age_s)
        pos_err_m = 1.5 * mpp + 12.0 * max(0.0, age_s)
        ang_err_deg = math.degrees(math.atan2(pos_err_m, dist_m))
        if ang_err_deg > 12.0:
            continue

        # Check alignment between ray (ship -> mark) and vector (mark -> own).
        # If the ray passes far outside a generous cone toward us, another ship is likely the target
        # or this red ship didn't fire toward our sector.
        dot = dx_m * to_own_x + dy_m * to_own_y
        cos_off = max(-1.0, min(1.0, dot / (dist_m * dist_to_own_m)))
        off_cone_deg = math.degrees(math.acos(cos_off))
        if off_cone_deg > max_miss_cone_deg:
            continue

        # Score candidate: prefer fresh sightings, small angular uncertainty, and direct alignment
        age_score = max(0.0, 1.0 - (age_s / max_age_s) * 0.55)
        geom_score = max(0.0, 1.0 - (ang_err_deg / 12.0) * 0.65)
        align_score = max(0.0, 1.0 - (off_cone_deg / max_miss_cone_deg) * 0.35)
        conf = age_score * geom_score * align_score

        course_rad = math.atan2(dx_m, -dy_m) % (2.0 * math.pi)
        candidates.append((conf, dist_m, course_rad))

    if not candidates:
        return None

    # Sort best confidence first
    candidates.sort(key=lambda item: (-item[0], item[1]))
    best_conf, best_dist, best_course = candidates[0]

    # Ambiguity check: if a second red ship gives a conflicting course (> 10 deg apart)
    # with nearly equal confidence, refuse to guess.
    if len(candidates) > 1:
        sec_conf, _, sec_course = candidates[1]
        diff = abs(math.remainder(best_course - sec_course, 2.0 * math.pi))
        if sec_conf >= best_conf - 0.12 and math.degrees(diff) > 10.0:
            return None

    if best_conf < min_confidence:
        return None

    return best_course, round(best_conf, 3)

import math


def coast(tracks, dots_now, now, mpp, max_coast=2.0, gate_px=2.5,
          slow=140.0, fast=230.0):
    """
    Job 82: Keep torpedo runs alive up to max_coast (2.0s) when a mark vanishes
    under a ship name or icon, then re-lock when it emerges on the straight ray.
    tracks: list of dicts {'id', 'pts': [(t, x, y), ...], 'vx', 'vy', 'last_seen', 'coasting'}
    dots_now: list of (x, y) from red_v2.dots() at timestamp `now`
    Returns updated active tracks list.
    """
    if not math.isfinite(now) or mpp <= 0.0:
        return tracks

    used_dots = set()
    alive = []

    # 1. Try matching existing tracks (live first, then coasting) against dots_now
    order = sorted(range(len(tracks)), key=lambda i: tracks[i].get('coasting', False))
    for idx in order:
        tr = tracks[idx]
        pts = tr['pts']
        t_last, x_last, y_last = pts[-1]
        dt = now - t_last
        if dt < 0.0 or dt > max_coast:
            continue

        # Predict position along fitted constant velocity vector
        vx, vy = tr.get('vx'), tr.get('vy')
        if vx is not None and vy is not None:
            px = x_last + vx * dt
            py = y_last + vy * dt
        else:
            px, py = x_last, y_last

        # Allow slightly wider gate when re-acquiring after occlusion
        gate = gate_px * (1.4 if tr.get('coasting', False) else 1.0)
        best_j, best_d = None, gate + 1e-6
        for j, (dx, dy) in enumerate(dots_now):
            if j in used_dots:
                continue
            d = math.hypot(dx - px, dy - py)
            if d <= gate and d < best_d:
                # If we have >=2 points, enforce torpedo speed bounds (140..230 m/s)
                t0, x0, y0 = pts[0]
                span = now - t0
                if span >= 0.3:
                    v_mps = math.hypot(dx - x0, dy - y0) * mpp / span
                    if not (slow <= v_mps <= fast):
                        continue
                best_j, best_d = j, d

        if best_j is not None:
            used_dots.add(best_j)
            nx, ny = dots_now[best_j]
            pts.append((now, nx, ny))
            # Re-fit straight velocity from first to newest point
            span = now - pts[0][0]
            if span > 1e-4:
                tr['vx'] = (nx - pts[0][0] * 0 - pts[0][1]) / span
                tr['vy'] = (ny - pts[0][2]) / span
            tr['last_seen'] = now
            tr['coasting'] = False
            alive.append(tr)
        elif (now - tr['last_seen']) <= max_coast and vx is not None:
            # No dot visible (occluded under name/icon): coast dead-reckoned up to 2.0s
            tr['coasting'] = True
            alive.append(tr)

    # 2. Spawn new tracks from unmatched dots
    for j, (dx, dy) in enumerate(dots_now):
        if j not in used_dots:
            alive.append({
                'id': f"T_{now:.2f}_{j}",
                'pts': [(now, dx, dy)],
                'vx': None,
                'vy': None,
                'last_seen': now,
                'coasting': False,
            })

    return alive

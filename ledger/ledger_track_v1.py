import math


def _unwrap_deg(angles_deg: list[float]) -> list[float]:
  """Unwrap sequence of angles in degrees so +/-180 wraparound never corrupts linear slope."""
  out = [angles_deg[0]]
  for a in angles_deg[1:]:
    diff = (a - out[-1] + 180.0) % 360.0 - 180.0
    out.append(out[-1] + diff)
  return out


def track(
    marks: list[tuple[float, float, float]],
    own_xy: tuple[float, float] | None,
    own_heading: float | None,
    meters_per_px: float = 87.5,
    min_drift_seconds: float = 1.2,
) -> tuple[float | None, float | None, float | None, int]:
  """Fit bearing (deg from bow, - = port), drift (deg/s), range (km), and frame count

  from minimap torpedo dots [(t, x, y), ...].

  Returns:
      (bearing, drift, km, frames) — drift is None until span >= min_drift_seconds
      and linear straight-line fit passes residual check.
  """
  if not marks or own_xy is None or own_heading is None or meters_per_px <= 0.0:
    return None, None, None, 0

  # Sort chronologically and deduplicate identical timestamps
  pts = sorted(marks, key=lambda m: m[0])
  clean: list[tuple[float, float, float]] = []
  for t, x, y in pts:
    if any(math.isnan(v) or math.isinf(v) for v in (t, x, y)):
      continue
    if not clean or (t - clean[-1][0]) > 1e-4:
      clean.append((float(t), float(x), float(y)))

  n = len(clean)
  if n == 0:
    return None, None, None, 0

  ox, oy = float(own_xy[0]), float(own_xy[1])
  hdg = float(own_heading)
  if any(math.isnan(v) or math.isinf(v) for v in (ox, oy, hdg)):
    return None, None, None, 0

  # Latest frame gives current bearing and range (km)
  t_last, x_last, y_last = clean[-1]
  dx_last = x_last - ox
  dy_last = y_last - oy  # minimap +y is South (down)
  dist_px = math.hypot(dx_last, dy_last)
  km = round((dist_px * float(meters_per_px)) / 1000.0, 2)

  # World compass bearing from own ship to torpedo (0 = North/UP, + = clockwise)
  world_brg = math.degrees(math.atan2(dx_last, -dy_last))
  bow_brg = round((world_brg - hdg + 180.0) % 360.0 - 180.0, 1)

  if n < 3:
    return bow_brg, None, km, n

  span = t_last - clean[0][0]
  if span < float(min_drift_seconds):
    return bow_brg, None, km, n

  # Verify straight-line motion in minimap pixels (rejects random dot swaps / noise)
  ts = [p[0] - clean[0][0] for p in clean]
  xs = [p[1] for p in clean]
  ys = [p[2] for p in clean]

  t_mean = sum(ts) / n
  var_t = sum((ti - t_mean) ** 2 for ti in ts)
  if var_t < 1e-6:
    return bow_brg, None, km, n

  vx = sum((ts[i] - t_mean) * (xs[i] - sum(xs) / n) for i in range(n)) / var_t
  vy = sum((ts[i] - t_mean) * (ys[i] - sum(ys) / n) for i in range(n)) / var_t
  speed_px_s = math.hypot(vx, vy)

  # Plausible minimap torpedo speed gate (0.8 to 4.5 px/s across 24..48 km maps)
  if not (0.8 <= speed_px_s <= 4.5):
    return bow_brg, None, km, n

  # Check linear fit residual (RMS pixel error must stay <= 1.2 px)
  x0 = sum(xs) / n - vx * t_mean
  y0 = sum(ys) / n - vy * t_mean
  rms_err = math.sqrt(
      sum(
          (xs[i] - (x0 + vx * ts[i])) ** 2 + (ys[i] - (y0 + vy * ts[i])) ** 2
          for i in range(n)
      )
      / n
  )
  if rms_err > 1.2:
    return bow_brg, None, km, n

  # Compute bow-relative bearing series and fit angular drift rate (deg/s)
  rel_series: list[float] = []
  for _, px, py in clean:
    wb = math.degrees(math.atan2(px - ox, -(py - oy)))
    rb = (wb - hdg + 180.0) % 360.0 - 180.0
    rel_series.append(rb)

  unwrapped = _unwrap_deg(rel_series)
  b_mean = sum(unwrapped) / n
  drift_deg_s = (
      sum((ts[i] - t_mean) * (unwrapped[i] - b_mean) for i in range(n)) / var_t
  )

  # Reject impossible angular jumps (> 25 deg/s)
  if abs(drift_deg_s) > 25.0:
    return bow_brg, None, km, n

  return bow_brg, round(drift_deg_s, 2), km, n

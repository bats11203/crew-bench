import math


def turning_path(
    turn_rate: float | None,
    knots: float | None,
    seconds: float = 30.0,
    step: float = 0.5,
) -> list[tuple[float, float]] | None:
  """Predict curved ship trajectory in ship-relative meters (ahead_m, starboard_m)

  at 0.5-second intervals.

  Args:
      turn_rate: Turn rate in deg/sec (+ = starboard/right, - = port/left).
      knots: Ship speed in knots (uses in-game 2.6 m/s per knot scale).
      seconds: Lookahead duration in seconds (default 30.0 s).
      step: Time step in seconds (default 0.5 s).

  Returns:
      List of (ahead_m, starboard_m) tuples for t = 0.5, 1.0, ..., seconds,
      or None if inputs are invalid.
  """
  if turn_rate is None or knots is None:
    return None
  if knots < 0.0 or knots > 55.0 or abs(turn_rate) > 20.0:
    return None
  if seconds <= 0.0 or step <= 0.0 or seconds > 120.0:
    return None

  v = float(knots) * 2.6  # m/s in-game scale (SEEN)
  omega = math.radians(float(turn_rate))  # rad/s (+ = starboard)

  n_steps = int(math.floor(float(seconds) / float(step) + 1e-9))
  if n_steps < 1:
    return None

  points: list[tuple[float, float]] = []
  straight = abs(float(turn_rate)) < 0.001

  for i in range(1, n_steps + 1):
    t = i * float(step)
    if straight:
      ahead_m = v * t
      starboard_m = 0.0
    else:
      theta = omega * t
      radius = v / omega
      ahead_m = radius * math.sin(theta)
      starboard_m = radius * (1.0 - math.cos(theta))

    points.append((round(ahead_m, 1), round(starboard_m, 1)))

  return points

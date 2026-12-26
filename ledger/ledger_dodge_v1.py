import math


def dodge(
    bearing: float | None,
    drift: float | None,
    km: float | None,
    knots: float | None,
    turn_circle: float = 900.0,
    rudder_time: float = 15.0,
    torp_knots: float = 70.0,
) -> tuple[str | None, float | None]:
  """Simulate 6 maneuvers (hold, port, starboard x normal / full_reverse)

  and return (best_action, min_miss_meters) or (None, None) when unsure.

  Args:
      bearing: Torpedo bearing from bow in degrees (-180..+180, minus = port).
      drift: Bearing drift rate in deg/sec (+ = drifting clockwise/starboard).
      km: Estimated range to torpedo in kilometers (e.g., 0.5 .. 4.0).
      knots: Own ship present speed in knots.
      turn_circle: Ship turning circle diameter in meters (e.g., 900.0 Yamato,
        770.0 Des Moines).
      rudder_time: Full-to-full rudder shift time in seconds (e.g., 22.1 Yamato,
        8.6 Des Moines).
      torp_knots: Assumed torpedo speed in knots (default 70.0 kt -> 182 m/s
        in-game scale).

  Returns:
      (best_maneuver, miss_meters) where best_maneuver is one of:
      "hold", "hold_reverse", "port", "port_reverse", "starboard",
      "starboard_reverse"
  """
  if None in (bearing, drift, km, knots):
    return None, None
  if not (0.05 <= float(km) <= 6.0) or not (0.0 <= float(knots) <= 55.0):
    return None, None
  if turn_circle <= 100.0 or rudder_time <= 0.1:
    return None, None

  R = float(km) * 1000.0
  B = math.radians(float(bearing))
  dB = math.radians(float(drift))
  v0 = float(knots) * 2.6  # own ship speed in m/s (SEEN)
  v_torp = float(torp_knots) * 2.6  # torpedo speed in m/s (SEEN)

  # Unit radial (toward torpedo) and tangential (clockwise) vectors at t=0
  ur_x, ur_y = math.sin(B), math.cos(B)
  ut_x, ut_y = math.cos(B), -math.sin(B)

  # Observed relative tangential speed = R * dB
  v_rel_t = R * dB
  # True torpedo tangential speed = v_rel_t + own_ship_tangential_speed (own vel = (0, v0))
  v_torp_t = v_rel_t + v0 * ut_y

  # Solve for torpedo radial speed (must be closing: v_torp_r < v0 * ur_y)
  rem_sq = v_torp**2 - v_torp_t**2
  if rem_sq <= 0.0:
    # Fallback if drift exceeds single-speed geometry: point torpedo directly at bow
    vtx, vty = -v_torp * ur_x, -v_torp * ur_y
  else:
    v_torp_r = -math.sqrt(rem_sq)
    vtx = v_torp_r * ur_x + v_torp_t * ur_x * 0.0 + v_torp_t * ut_x
    vty = v_torp_r * ur_y + v_torp_t * ut_y

  tx0 = R * ur_x
  ty0 = R * ur_y

  # Ship turning & braking parameters (SEEN: 75% turn speed retention; 30s baseline crash stop)
  turn_radius = float(turn_circle) / 2.0
  half_rudder_t = float(rudder_time) / 2.0  # time from center (0) to full lock (1)
  max_omega = (v0 / turn_radius) if v0 > 0.5 else 0.0
  decel_rev = max(v0, 25.0 * 2.6) / 30.0  # ~30 s full-to-zero crash-stop rate
  turn_scrub_rate = (v0 * 0.25) / 8.0  # speed bleeds toward 75% over ~8 s in hard turn

  maneuvers = [
      ("hold", 0.0, False),
      ("hold_reverse", 0.0, True),
      ("port", -1.0, False),
      ("port_reverse", -1.0, True),
      ("starboard", 1.0, False),
      ("starboard_reverse", 1.0, True),
  ]

  dt = 0.25
  max_t = min(25.0, (R / max(v_torp * 0.5, 50.0)) + 5.0)
  steps = int(max_t / dt)

  best_name: str | None = None
  best_miss = -1.0

  for name, target_rudder, use_reverse in maneuvers:
    sx, sy = 0.0, 0.0
    heading = 0.0  # 0 rad = North (+y)
    spd = v0
    rudder = 0.0
    min_dist = float("inf")

    for i in range(1, steps + 1):
      t = i * dt

      # 1. Spool rudder linearly toward target (-1, 0, +1)
      if target_rudder != 0.0:
        step_r = dt / max(half_rudder_t, 0.1)
        if rudder < target_rudder:
          rudder = min(target_rudder, rudder + step_r)
        elif rudder > target_rudder:
          rudder = max(target_rudder, rudder - step_r)

      # 2. Update speed (full reverse braking + turning drag)
      if use_reverse:
        spd = max(-v0 * 0.35, spd - decel_rev * dt)
      elif abs(rudder) > 0.1:
        target_turn_spd = v0 * 0.75
        if spd > target_turn_spd:
          spd = max(target_turn_spd, spd - turn_scrub_rate * abs(rudder) * dt)

      # 3. Update heading & ship position
      # Tighter radius as speed drops (scale omega by rudder and speed ratio)
      spd_factor = (spd / v0) if v0 > 0.5 else 0.0
      omega = max_omega * rudder * max(0.35, abs(spd_factor))
      heading += omega * dt
      sx += spd * math.sin(heading) * dt
      sy += spd * math.cos(heading) * dt

      # 4. Update torpedo position & measure distance to ship center
      tx = tx0 + vtx * t
      ty = ty0 + vty * t
      dist = math.hypot(tx - sx, ty - sy)
      if dist < min_dist:
        min_dist = dist

    if min_dist > best_miss:
      best_miss = min_dist
      best_name = name

  if best_name is None:
    return None, None

  return best_name, round(best_miss, 1)

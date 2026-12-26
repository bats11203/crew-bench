import math
from island_v3 import seconds_to_land, land_on_curve

ACT = ['hold', 'port', 'starboard', 'hold_reverse', 'port_reverse', 'starboard_reverse']

def _turn_rate_deg_s(knots, turn_radius_m, mps_per_knot=2.6):
    """Steady turn rate in deg/s from speed (knots) and turning radius (m)."""
    if turn_radius_m <= 0.0 or knots <= 0.0:
        return 0.0
    v_mps = knots * mps_per_knot
    return math.degrees(v_mps / turn_radius_m)

def safe_actions(land, own, heading, ship, mpp, min_clear_s=15.0):
    """Return the set of safe action indices (0..5) that stay clear of land for >= min_clear_s.

    ship: tuple/list where ship[0] = top knots, ship[1] = turn_radius_m,
          and optional ship[3] = length_m (defaults to 260 m -> half_len=130).
    """
    if land is None:
        return set(range(6))

    x, y = float(own[0]), float(own[1])
    top_knots = float(ship[0])
    radius_m = float(ship[1])
    half_len = float(ship[3]) * 0.5 if len(ship) >= 4 else 130.0
    beam = max(14.0, half_len * 0.16)

    # Effective average speed over the next 15 s:
    # - Straight ahead ('hold'): full speed
    # - Hard turn ('port', 'starboard'): ship bleeds ~20% speed in a steady turn
    # - Reverse ('hold_reverse', 'port_reverse', 'starboard_reverse'):
    #   decelerating from full ahead averages ~55% of top speed over 15 s
    fwd_knots = top_knots
    turn_knots = top_knots * 0.80
    rev_knots = top_knots * 0.55

    rate_turn = _turn_rate_deg_s(turn_knots, radius_m)
    rate_rev_turn = _turn_rate_deg_s(rev_knots, radius_m)

    checks = {
        0: seconds_to_land(land, x, y, heading, fwd_knots, mpp, half_len, beam, min_clear_s),
        1: land_on_curve(land, x, y, heading, turn_knots, -rate_turn, mpp, half_len, beam, min_clear_s),
        2: land_on_curve(land, x, y, heading, turn_knots, +rate_turn, mpp, half_len, beam, min_clear_s),
        3: seconds_to_land(land, x, y, heading, rev_knots, mpp, half_len, beam, min_clear_s),
        4: land_on_curve(land, x, y, heading, rev_knots, -rate_rev_turn, mpp, half_len, beam, min_clear_s),
        5: land_on_curve(land, x, y, heading, rev_knots, +rate_rev_turn, mpp, half_len, beam, min_clear_s),
    }

    return {a for a, t_hit in checks.items() if t_hit is None or t_hit >= min_clear_s}

def pick_best_safe_action(h, safe_set):
    """Pick the lowest-hit safe action, or fallback to hold (0) if all turns are blocked."""
    # Always allow 'hold' (0) as the baseline comparison so say_turn() sees
    # h[0] - h[k] == 0.0 when no safe turn exists and speaks danger only.
    candidates = safe_set | {0}
    return min(candidates, key=lambda a: (h[a], a))

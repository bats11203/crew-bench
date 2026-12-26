import math

# Ladder tick y-coordinates at 1080p:
# Full (1.0), 3/4 (0.75), 1/2 (0.50), 1/4 (0.25), STOP (0.0), Reverse (-1.0 tick)
LADDER_Y = (903.0, 926.0, 949.0, 972.0, 995.0, 1018.0)
Y_FULL = 903.0
Y_STOP = 995.0
Y_REV = 1018.0
STEP_PX = 23.0  # exact 23.0 px spacing between every adjacent label


def knots_from_arrow(y, top_knots, history=None, rev_ratio=0.45):
    """Estimate current ship speed in knots (signed: negative = astern) and confidence
    from the 1080p speed-ladder arrow y-position and top_knots alone.

    Parameters
    ----------
    y : float
        Measured arrow tip y-coordinate in pixels at 1080p (903 = Full, 995 = STOP, 1018 = Reverse).
    top_knots : float
        Ship's base maximum forward speed in knots (e.g. Yamato=27, Des Moines=33, Shimakaze=39).
    history : sequence of (t_sec, y_px) or None
        Recent arrow sightings used to detect jitter, steady speed, or active acceleration/turning bleed.
    rev_ratio : float
        Max reverse speed as a fraction of top_knots (WoWS ships typically back at ~40–50% of top ahead).

    Returns
    -------
    tuple (knots, confidence)
        knots : float (signed knots; >0 ahead, 0 stopped, <0 astern)
        confidence : float in [0.0, 1.0]
    """
    if y is None or not math.isfinite(y) or top_knots <= 0.0:
        return 0.0, 0.0

    # Clamp slightly outside [903, 1018] to absorb +-1 px reader noise and speed flags/boosts
    y_clamped = max(Y_FULL - 6.0, min(Y_REV + 2.0, float(y)))

    # 1. Piecewise linear mapping anchored at STOP (y = 995.0)
    # Ahead ticks (903..995) span 4 equal 23-px intervals -> exact linear fraction of top_knots.
    # Reverse tick (995..1018) spans 1 23-px interval -> scales to -rev_ratio * top_knots.
    if y_clamped <= Y_STOP:
        frac = (Y_STOP - y_clamped) / (Y_STOP - Y_FULL)  # 0.0 at 995 -> 1.0 at 903
        knots = frac * float(top_knots)
    else:
        rev_frac = (y_clamped - Y_STOP) / (Y_REV - Y_STOP)  # 0.0 at 995 -> 1.0 at 1018
        knots = -rev_frac * float(top_knots) * float(rev_ratio)

    # Snap tiny +-0.5 px jitter right on STOP (995) to 0.0 kts
    if abs(y_clamped - Y_STOP) <= 0.5:
        knots = 0.0

    # 2. Confidence estimation from pixel quantization (+-1 px) and recent history
    # 1 px ahead = top_knots / 92.0 (~0.29 to 0.42 kts); 1 px astern = (top_knots * rev_ratio) / 23.0
    if y_clamped <= Y_STOP:
        base_conf = 0.92
    else:
        # Reverse ratio varies slightly by hull/nation (~0.40..0.52), so astern has slightly lower certainty
        base_conf = 0.78

    # Above 903 (e.g., Sierra Mike flag +5% or Engine Boost +8..20%) extrapolates cleanly, slightly less certain
    if y < Y_FULL - 1.0:
        base_conf -= 0.08

    # Use history [(t, y), ...] to check smoothness / rate of change
    if history and len(history) >= 2:
        valid = [(float(t), float(yy)) for t, yy in history if yy is not None and math.isfinite(yy)]
        if len(valid) >= 2:
            t0, y0 = valid[-2]
            t1, y1 = valid[-1]
            dt = max(1e-3, t1 - t0)
            dy_dt = abs(y1 - y0) / dt  # px/s

            # Large jump (> 18 px/s, ~0.2 top_knots/s) signals a single-frame reader glitch
            if dy_dt > 18.0:
                base_conf -= 0.35
            # Rapid acceleration/braking (> 4 px/s) adds small lag uncertainty
            elif dy_dt > 4.0:
                base_conf -= 0.06

            # Smooth multi-frame track boosts confidence
            if len(valid) >= 4 and dy_dt <= 12.0:
                base_conf = min(0.96, base_conf + 0.04)

    conf = max(0.10, min(0.96, base_conf))
    return round(knots, 2), round(conf, 3)

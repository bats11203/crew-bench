_ACTION_PHRASES: dict[str, str] = {
    "port": "hard port",
    "port_reverse": "port, reverse",
    "starboard": "hard starboard",
    "starboard_reverse": "starboard, reverse",
    "hold_reverse": "full reverse",
    "hold": "hold course",
}


def say_turn(
    hits_hold: float | None,
    hits_best: float | None,
    frames: int,
    land_seconds: float | None,
    action: str | None,
    side: str = "port",
    water_clear: bool = True,
) -> str:
  """Return the spoken torpedo callout (<= 4 words).

  Names only the danger when track is unconfirmed, hit savings < 0.5,
  or water on the turn side is blocked/unverified.

  Args:
      hits_hold: Expected hits (0..5) on 5-torpedo fan if holding course.
      hits_best: Expected hits (0..5) on best maneuver from dodge().
      frames: Number of consecutive frames confirming this track.
      land_seconds: Seconds until grounding on chosen turn (None = no land on
        path).
      action: Best maneuver key from dodge() ("port", "port_reverse", etc.).
      side: Hull-relative threat side ("port", "starboard", "ahead", "astern").
      water_clear: True if turning_path() + land_mask() ran cleanly on that
        side.

  Returns:
      Concise spoken phrase (2 to 4 words).
  """
  clean_side = (
      side.strip().lower()
      if side in ("port", "starboard", "ahead", "astern")
      else "port"
  )
  danger_only = f"Torpedoes, {clean_side}"

  if hits_hold is None or hits_best is None or action is None:
    return danger_only

  # Gate 1: Two-frame confirmation (SEEN rule)
  if int(frames) < 2:
    return danger_only

  # Gate 2: Meaningful hit reduction on 5-torpedo fan (>= 0.5 hits saved)
  if (float(hits_hold) - float(hits_best)) < 0.5:
    return danger_only

  # Gate 3: Clear water on the turn side (must be verified and > 15 s from land)
  if not water_clear:
    return danger_only
  if land_seconds is not None and float(land_seconds) <= 15.0:
    return danger_only

  cmd = _ACTION_PHRASES.get(action)
  if cmd is None:
    return danger_only

  return f"Torpedoes {clean_side}—{cmd}"

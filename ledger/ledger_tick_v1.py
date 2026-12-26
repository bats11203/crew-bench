from dataclasses import dataclass
import math


@dataclass
class TrackInput:
  track_id: str  # Stable ID for one torpedo fan/smear
  side: str  # "port", "starboard", "ahead", "astern"
  line: str  # Output from say_turn() (<= 4 words)
  action: str | None  # Recommended maneuver ("port_reverse", "hold", None, etc.)
  tti_sec: float  # Estimated time-to-impact (seconds)
  frames: int  # Confirmed frame count (>= 2 to speak)


class BridgeArbiter:

  def __init__(
      self,
      repeat_cooldown: float = 6.0,
      stale_after: float = 8.0,
      both_sides_window: float = 1.5,
  ):
    self.repeat_cooldown = float(repeat_cooldown)
    self.stale_after = float(stale_after)
    self.both_sides_window = float(both_sides_window)
    self._seen: dict[str, dict] = {}
    self._line_history: dict[str, float] = {}
    self._both_sides_spoken_at: float = -1e9

  def tick(
      self,
      tracks: list[TrackInput],
      now: float,
      both_sides_line: str | None = None,
  ) -> str | None:
    if math.isnan(now) or math.isinf(now):
      return None

    # Evict tracks unseen for > stale_after seconds
    for tid in [
        k
        for k, v in self._seen.items()
        if (now - v["last_seen"]) > self.stale_after
    ]:
      del self._seen[tid]

    confirmed = [t for t in tracks if t.frames >= 2 and t.line]
    for t in confirmed:
      if t.track_id in self._seen:
        self._seen[t.track_id]["last_seen"] = now

    if not confirmed:
      return None

    # Simultaneous port + starboard crossfire: say "Torpedoes both sides" first
    ports = [t for t in confirmed if t.side.lower() == "port"]
    stbds = [t for t in confirmed if t.side.lower() == "starboard"]
    if ports and stbds:
      t_port = max(
          self._seen.get(t.track_id, {}).get("last_seen", now) for t in ports
      )
      t_stbd = max(
          self._seen.get(t.track_id, {}).get("last_seen", now) for t in stbds
      )
      if abs(t_port - t_stbd) <= self.both_sides_window:
        line = both_sides_line or "Torpedoes both sides"
        if (
            self._can_speak_line(line, now)
            and (now - self._both_sides_spoken_at) >= self.repeat_cooldown
        ):
          for t in ports + stbds:
            self._record(t, line, now)
          self._both_sides_spoken_at = now
          return line

    # Most urgent track (shortest time-to-impact) first
    confirmed.sort(
        key=lambda t: t.tti_sec if not math.isnan(t.tti_sec) else 999.0
    )

    for t in confirmed:
      prev = self._seen.get(t.track_id)
      if prev is None:
        if self._can_speak_line(t.line, now):
          self._record(t, t.line, now)
          return t.line
      elif t.action != prev["last_action"] and t.line != prev["last_line"]:
        if self._can_speak_line(t.line, now):
          self._record(t, t.line, now)
          return t.line

    return None

  def _can_speak_line(self, line: str, now: float) -> bool:
    last_t = self._line_history.get(line.strip().lower())
    return last_t is None or (now - last_t) >= self.repeat_cooldown

  def _record(self, t: TrackInput, spoken_line: str, now: float) -> None:
    self._seen[t.track_id] = {
        "last_action": t.action,
        "last_line": spoken_line,
        "last_seen": now,
    }
    self._line_history[spoken_line.strip().lower()] = now

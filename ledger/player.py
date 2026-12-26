"""Non-blocking Windows WAV player using Python standard library (winsound) only."""

import math
import os
import time
import wave
import winsound
from lines import lookup


def _wav_duration_s(wav_path):
    """Read exact WAV playback length in seconds from header."""
    try:
        with wave.open(wav_path, "rb") as wf:
            frames = wf.getnframes()
            rate = wf.getframerate()
            if rate > 0:
                return frames / float(rate)
    except Exception:
        pass
    return 1.5


class Player:
    """Plays pre-rendered WAV callouts asynchronously via winsound.

    - Never blocks the main 4 FPS loop (SND_ASYNC).
    - Drops non-urgent calls while an active clip is still playing.
    - Immediately interrupts any playing clip when an urgent torpedo call
      (urgency_seconds < 8.0) arrives.
    """

    def __init__(self, audio_dir="audio", urgent_s=8.0):
        self.audio_dir = str(audio_dir)
        self.urgent_s = float(urgent_s)
        self._durations = {}
        self._busy_until = 0.0
        self._current_file = None

    def stop(self):
        """Stop any currently playing WAV immediately."""
        winsound.PlaySound(None, winsound.SND_PURGE)
        self._busy_until = 0.0
        self._current_file = None

    def play(self, line_or_file, now=None, officer="Torpedo", urgency_seconds=999.0):
        """Start playing a WAV line immediately without blocking.

        Returns True if playback started, False if busy or file missing.
        """
        t_now = time.monotonic() if now is None else float(now)
        is_urgent = (
            str(officer).lower() == "torpedo"
            and urgency_seconds is not None
            and math.isfinite(urgency_seconds)
            and float(urgency_seconds) < self.urgent_s
        )

        # Do not cut off a playing clip unless an urgent (< 8 s) torpedo call arrives
        if t_now < self._busy_until and not is_urgent:
            return False

        # Resolve spoken text via lines.py or accept a direct .wav filename
        item = lookup(line_or_file)
        fname = item["file"] if item is not None else str(line_or_file)
        wav_path = fname if os.path.isabs(fname) else os.path.join(self.audio_dir, fname)

        if not os.path.isfile(wav_path):
            return False

        if t_now < self._busy_until and is_urgent:
            winsound.PlaySound(None, winsound.SND_PURGE)

        dur = self._durations.get(wav_path)
        if dur is None:
            dur = _wav_duration_s(wav_path)
            self._durations[wav_path] = dur

        # SND_FILENAME | SND_ASYNC plays from disk on Windows audio thread with zero blocking
        winsound.PlaySound(wav_path, winsound.SND_FILENAME | winsound.SND_ASYNC)
        self._busy_until = t_now + dur
        self._current_file = wav_path
        return True

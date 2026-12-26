import math

class Voice:
    """Arbitrates spoken lines across bridge officers.

    Rules:
    - Torpedo officer has top priority over other officers.
    - Only one line speaks at a time (~1.5 s duration); nothing starts while
      busy unless an urgent torpedo call (urgency_seconds < 8.0) preempts it.
    - Never issue conflicting rudder/helm orders within 6.0 s of a spoken order.
    - Losing calls wait in a short queue for at most 3.0 s, then drop as stale.
    - Deduplicate identical lines within 6.0 s to keep the bridge calm.
    """

    def __init__(self, speech_dur=1.5, conflict_cool=6.0, max_wait=3.0, repeat_cool=6.0):
        self.speech_dur = float(speech_dur)
        self.conflict_cool = float(conflict_cool)
        self.max_wait = float(max_wait)
        self.repeat_cool = float(repeat_cool)

        self.busy_until = -1e9
        self.last_order = None
        self.last_order_time = -1e9
        self.last_spoken_line = {}
        self.pending = []  # list of dicts: {'officer', 'line', 'urg', 'order', 'queued_at'}

    @staticmethod
    def _rank(officer):
        return 0 if str(officer).lower() == "torpedo" else 1

    @staticmethod
    def _clean_line(line):
        """Enforce <= 4 words per clause ('Danger. Turn' or single <= 4-word line)."""
        if not line:
            return ""
        parts = [p.strip() for p in str(line).split(".") if p.strip()]
        trimmed = [" ".join(p.split()[:4]) for p in parts[:2]]
        return ". ".join(trimmed)

    def _conflicts_with_recent(self, order, now):
        if order is None or self.last_order is None:
            return False
        if (now - self.last_order_time) >= self.conflict_cool:
            return False
        # Port and starboard directly fight each other; reverse also conflicts
        # with a fresh rudder commitment unless it is the same order.
        return str(order).lower() != str(self.last_order).lower()

    def _is_duplicate(self, line, now):
        key = line.lower()
        return (now - self.last_spoken_line.get(key, -1e9)) < self.repeat_cool

    def speak(self, calls, now):
        if not math.isfinite(now):
            return None

        # 1. Drop stale queued calls (> 3.0 s old)
        offered = {self._clean_line(c[1]).lower() for c in (calls or []) if c and len(c) >= 4}
        self.pending = [
            item for item in self.pending
            if (now - item["queued_at"]) <= self.max_wait and item["line"].lower() in offered
        ]                                                      # Gunnery: a line its officer no longer offers is dropped

        # 2. Ingest new calls (refresh existing matching line in queue, or append)
        for call in (calls or []):
            if not call or len(call) < 4:
                continue
            officer, raw_line, urg, order = call[0], call[1], call[2], call[3]
            line = self._clean_line(raw_line)
            if not line:
                continue
            urg_val = float(urg) if (urg is not None and math.isfinite(urg)) else 999.0
            ord_val = str(order).lower() if order else None

            updated = False
            for item in self.pending:
                if item["officer"] == officer and item["line"].lower() == line.lower():
                    item["urg"] = min(item["urg"], urg_val)
                    item["order"] = ord_val
                    updated = True
                    break
            if not updated:
                self.pending.append({
                    "officer": str(officer),
                    "line": line,
                    "urg": urg_val,
                    "order": ord_val,
                    "queued_at": now,
                })

        if not self.pending:
            return None

        # 3. Sort candidates: torpedoes first, then lowest urgency_seconds, then earliest queued
        self.pending.sort(
            key=lambda x: (self._rank(x["officer"]), x["urg"], x["queued_at"])
        )

        # 4. Check if audio channel is busy (~1.5 s per line)
        is_busy = now < self.busy_until

        for idx, cand in enumerate(self.pending):
            is_urgent_torp = (
                self._rank(cand["officer"]) == 0 and cand["urg"] < 8.0
            )
            if is_busy and not is_urgent_torp:
                continue

            # Drop if recently repeated
            if self._is_duplicate(cand["line"], now):
                continue                                       # Gunnery: look at the next one

            # Never speak an order that fights an active order within 6.0 s
            if self._conflicts_with_recent(cand["order"], now):
                # If a torpedo warning has a conflicting turn, strip the turn and
                # warn of danger only rather than staying silent on torpedoes.
                if self._rank(cand["officer"]) == 0 and "." in cand["line"]:
                    danger_only = cand["line"].split(".")[0].strip()
                    if danger_only and not self._is_duplicate(danger_only, now):
                        self.pending.pop(idx)
                        self.busy_until = now + self.speech_dur
                        self.last_spoken_line[danger_only.lower()] = now
                        return danger_only
                # Otherwise hold/skip conflicting order while the 6 s lock is active
                continue

            # Winner selected: consume from queue, update timers and order lock
            self.pending.pop(idx)
            self.busy_until = now + self.speech_dur
            self.last_spoken_line[cand["line"].lower()] = now
            if cand["order"] is not None:
                self.last_order = cand["order"]
                self.last_order_time = now
            return cand["line"]

        return None

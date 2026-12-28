import math

def side_word(bearing_deg, last=None):
    b = ((bearing_deg + 180.0) % 360.0) - 180.0
    if b == -180.0 and bearing_deg > 0:
        b = 180.0
    ab = abs(b)

    if last == "ahead":
        if ab <= 20.0:
            return "ahead"
    elif last == "astern":
        if ab >= 160.0:
            return "astern"
    elif last == "starboard":
        if 10.0 <= b <= 170.0:
            return "starboard"
    elif last == "port":
        if -170.0 <= b <= -10.0:
            return "port"

    if ab <= 15.0:
        return "ahead"
    if ab >= 165.0:
        return "astern"
    return "starboard" if b > 0.0 else "port"


class TwoStage:
    def __init__(self):
        self._planes = []  # list of (t, x, y)
        self._last_spoken = None  # (word, x, y, now)

    def planes(self, marks, now):
        self._planes = [p for p in self._planes if 0.0 <= (now - p[0]) <= 60.0]     # Sextant: kept 60 s, so a torpedo that came from a plane stays so; the 8 s window is in _from_plane
        for x, y in marks:
            self._planes.append((now, x, y))

    def _from_plane(self, first):
        x0, y0, t0 = first
        for pt, px, py in self._planes:
            if (t0 - 8.0) <= pt <= t0:
                if math.hypot(x0 - px, y0 - py) <= 6.0:
                    return True
        return False

    def word(self, first, x, y, bearing, seconds, sure, now):
        if self._from_plane(first) and not sure and seconds >= 8.0:
            return None

        last = None
        if self._last_spoken is not None:
            lw, lx, ly, lt = self._last_spoken
            if 0.0 <= (now - lt) <= 10.0 and math.hypot(x - lx, y - ly) <= 8.0:
                last = lw

        return side_word(bearing, last)

    def spoken(self, word, x, y, now):
        self._last_spoken = (word, x, y, now)


def _self_test():
    ts = TwoStage()
    ts.planes([(100.0, 100.0)], 10.0)
    F, G = (101.0, 102.0, 10.5), (150.0, 150.0, 10.5)
    assert ts.word(F, 105.0, 110.0, -60.0, 12.0, False, 11.5) is None, "Test 1 failed"
    assert ts.word(F, 105.0, 110.0, -60.0, 12.0, True, 11.5) == "port", "Test 2 failed"
    assert ts.word(F, 105.0, 110.0, -60.0, 7.0, False, 11.5) == "port", "Test 3 failed"
    assert ts.word(G, 105.0, 110.0, -60.0, 12.0, False, 11.5) == "port", "Test 4 failed"
    ts.spoken("ahead", 105.0, 110.0, 11.5)
    assert ts.word(G, 107.0, 111.0, 18.0, 12.0, True, 12.0) == "ahead", "Test 5 failed"
    assert ts.word(G, 107.0, 111.0, 18.0, 12.0, True, 30.0) == "starboard", "Test 6 failed"

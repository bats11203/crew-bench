# Written by Vesper (Google AI Mode, browser on the Z790), 2026-12-27, turn 4. Not in the crew program.
import math

def first_word(bearings, seconds, sure):
    if not bearings:
        return (None, False)

    def to_word(angle):
        if -15.0 <= angle <= 15.0:
            return "ahead"
        if angle >= 165.0 or angle <= -165.0:
            return "astern"
        return "starboard" if angle > 0 else "port"

    recent = bearings[-4:]
    words = {to_word(b) for b in recent}

    if seconds >= 8 and not sure:
        if len(recent) < 4 or len(words) != 1:
            return (None, False)

    sin_sum = sum(math.sin(math.radians(b)) for b in recent)
    cos_sum = sum(math.cos(math.radians(b)) for b in recent)
    avg_angle = math.degrees(math.atan2(sin_sum, cos_sum))

    return (to_word(avg_angle), True)

assert first_word([], 5, True) == (None, False)
assert first_word([179, -179, 178, -178], 10, False) == ("astern", True)
assert first_word([-160, 170, 175], 9, False) == (None, False)
assert first_word([-160, 170, 175], 7, False) == ("astern", True)
assert first_word([10, 20], 10, True) == ("ahead", True)
assert first_word([-85, -95, -90, -88], 12, False) == ("port", True)
assert first_word([40, 50, 45, 42], 12, False) == ("starboard", True)
assert first_word([-150], 13.75, False) == (None, False)
assert first_word([-150, -155, 172, 171, 173, 170], 12.75, False) == ("astern", True)
print("9 of 9 asserts passed")

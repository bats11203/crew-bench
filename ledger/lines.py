"""Fixed bridge crew callout catalog: every spoken line mapped once to its WAV filename and officer."""

LINES = [
    {"key": "torp_unknown", "text": "Torpedoes", "file": "torp_unknown.wav", "officer": "Torpedo"},
    # Torpedo officer — single-line danger warnings
    {"key": "torp_port", "text": "Torpedoes, port", "file": "torp_port.wav", "officer": "Torpedo"},
    {"key": "torp_starboard", "text": "Torpedoes, starboard", "file": "torp_starboard.wav", "officer": "Torpedo"},
    {"key": "torp_ahead", "text": "Torpedoes, ahead", "file": "torp_ahead.wav", "officer": "Torpedo"},
    {"key": "torp_astern", "text": "Torpedoes, astern", "file": "torp_astern.wav", "officer": "Torpedo"},
    {"key": "torp_both", "text": "Torpedoes both sides", "file": "torp_both.wav", "officer": "Torpedo"},

    # Torpedo officer — standalone rudder/engine orders (follow-up or joint turn)
    {"key": "turn_port", "text": "Hard port", "file": "turn_port.wav", "officer": "Torpedo"},
    {"key": "turn_starboard", "text": "Hard starboard", "file": "turn_starboard.wav", "officer": "Torpedo"},
    {"key": "turn_reverse", "text": "Full reverse", "file": "turn_reverse.wav", "officer": "Torpedo"},
    {"key": "turn_rev_port", "text": "Reverse, port", "file": "turn_rev_port.wav", "officer": "Torpedo"},
    {"key": "turn_rev_starboard", "text": "Reverse, starboard", "file": "turn_rev_starboard.wav", "officer": "Torpedo"},

    # Torpedo officer — combined danger + turn lines (<= 4 words per clause)
    {"key": "torp_port_hard_port", "text": "Torpedoes, port. Hard port", "file": "torp_port_hard_port.wav", "officer": "Torpedo"},
    {"key": "torp_port_hard_starboard", "text": "Torpedoes, port. Hard starboard", "file": "torp_port_hard_starboard.wav", "officer": "Torpedo"},
    {"key": "torp_port_full_reverse", "text": "Torpedoes, port. Full reverse", "file": "torp_port_full_reverse.wav", "officer": "Torpedo"},
    {"key": "torp_port_rev_port", "text": "Torpedoes, port. Reverse, port", "file": "torp_port_rev_port.wav", "officer": "Torpedo"},
    {"key": "torp_port_rev_starboard", "text": "Torpedoes, port. Reverse, starboard", "file": "torp_port_rev_starboard.wav", "officer": "Torpedo"},

    {"key": "torp_starboard_hard_port", "text": "Torpedoes, starboard. Hard port", "file": "torp_starboard_hard_port.wav", "officer": "Torpedo"},
    {"key": "torp_starboard_hard_starboard", "text": "Torpedoes, starboard. Hard starboard", "file": "torp_starboard_hard_starboard.wav", "officer": "Torpedo"},
    {"key": "torp_starboard_full_reverse", "text": "Torpedoes, starboard. Full reverse", "file": "torp_starboard_full_reverse.wav", "officer": "Torpedo"},
    {"key": "torp_starboard_rev_port", "text": "Torpedoes, starboard. Reverse, port", "file": "torp_starboard_rev_port.wav", "officer": "Torpedo"},
    {"key": "torp_starboard_rev_starboard", "text": "Torpedoes, starboard. Reverse, starboard", "file": "torp_starboard_rev_starboard.wav", "officer": "Torpedo"},

    {"key": "torp_ahead_hard_port", "text": "Torpedoes, ahead. Hard port", "file": "torp_ahead_hard_port.wav", "officer": "Torpedo"},
    {"key": "torp_ahead_hard_starboard", "text": "Torpedoes, ahead. Hard starboard", "file": "torp_ahead_hard_starboard.wav", "officer": "Torpedo"},
    {"key": "torp_ahead_full_reverse", "text": "Torpedoes, ahead. Full reverse", "file": "torp_ahead_full_reverse.wav", "officer": "Torpedo"},
    {"key": "torp_ahead_rev_port", "text": "Torpedoes, ahead. Reverse, port", "file": "torp_ahead_rev_port.wav", "officer": "Torpedo"},
    {"key": "torp_ahead_rev_starboard", "text": "Torpedoes, ahead. Reverse, starboard", "file": "torp_ahead_rev_starboard.wav", "officer": "Torpedo"},

    {"key": "torp_astern_hard_port", "text": "Torpedoes, astern. Hard port", "file": "torp_astern_hard_port.wav", "officer": "Torpedo"},
    {"key": "torp_astern_hard_starboard", "text": "Torpedoes, astern. Hard starboard", "file": "torp_astern_hard_starboard.wav", "officer": "Torpedo"},
    {"key": "torp_astern_full_reverse", "text": "Torpedoes, astern. Full reverse", "file": "torp_astern_full_reverse.wav", "officer": "Torpedo"},
    {"key": "torp_astern_rev_port", "text": "Torpedoes, astern. Reverse, port", "file": "torp_astern_rev_port.wav", "officer": "Torpedo"},
    {"key": "torp_astern_rev_starboard", "text": "Torpedoes, astern. Reverse, starboard", "file": "torp_astern_rev_starboard.wav", "officer": "Torpedo"},

    # Torpedo officer — all-clear
    {"key": "torp_passed", "text": "Torpedoes passed", "file": "torp_passed.wav", "officer": "Torpedo"},

    # Navigator — island avoidance
    {"key": "island_port_clear", "text": "Island ahead, port clear", "file": "island_port_clear.wav", "officer": "Navigator"},
    {"key": "island_starboard_clear", "text": "Island ahead, starboard clear", "file": "island_starboard_clear.wav", "officer": "Navigator"},
]

BY_TEXT = {item["text"].strip().lower(): item for item in LINES}
BY_KEY = {item["key"]: item for item in LINES}


def lookup(text):
    """Return catalog dict {'key', 'text', 'file', 'officer'} for a spoken line, or None."""
    if not text:
        return None
    norm = " ".join(str(text).strip().lower().split())
    return BY_TEXT.get(norm)

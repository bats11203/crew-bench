from collections import deque
import numpy as np


class NameMaskTracker:
    """Tracks persistent red horizontal text spans across frames so moving torpedoes

    can be isolated when passing beside or behind ship names.
    """

    def __init__(self, history_len=3, min_hits=2, dilate_x=1, dilate_y=1):
        self.history = deque(maxlen=history_len)
        self.min_hits = min_hits
        self.dilate_x = dilate_x
        self.dilate_y = dilate_y

    def _dilate(self, mask):
        out = mask.copy()
        h, w = mask.shape
        for dy in range(-self.dilate_y, self.dilate_y + 1):
            for dx in range(-self.dilate_x, self.dilate_x + 1):
                if dy == 0 and dx == 0:
                    continue
                y0_src = max(0, -dy)
                y1_src = min(h, h - dy)
                x0_src = max(0, -dx)
                x1_src = min(w, w - dx)
                out[y0_src + dy : y1_src + dy, x0_src + dx : x1_src + dx] |= (
                    mask[y0_src:y1_src, x0_src:x1_src]
                )
        return out

    def update_and_subtract(self, raw_red_mask, name_span_mask):
        """
        raw_red_mask: bool HxW array of all red pixels on the minimap.
        name_span_mask: bool HxW array of wide horizontal runs (>= 9 px) caught by the 1x9 wipe.
        Returns: bool HxW array of red pixels with persistent name spans removed,
                 preserving new pixels that just entered a known name zone.
        """
        if len(self.history) >= self.min_hits:
            counts = np.sum(self.history, axis=0)
            persistent_names = counts >= self.min_hits
            persistent_names = self._dilate(persistent_names)
        else:
            persistent_names = name_span_mask

        # Subtract only pixels that have sat in the name mask across prior frames
        clean_mask = raw_red_mask & (~persistent_names)

        # Record this frame's wide horizontal runs for future frames
        self.history.append(name_span_mask.copy())
        return clean_mask


def step_frame(
    frame_rgb,
    own_xy,
    own_hdg_deg,
    own_speed_kts,
    m_per_px,
    now_s,
    ship_specs,
    name_tracker,
    tracks,
    speech_state,
):
    """Per-frame pipeline order and exact data handoffs.

    1. dots()       -> raw_red_mask, name_span_mask -> name_tracker -> clean_dots_xy
    2. line()       -> associates clean_dots_xy to existing tracks, fits map course & speed
    3. coast()      -> advances unmatched tracks up to 2.0 s, expires older tracks
    4. first_sight()-> opens new tracks for unassociated clean_dots_xy
    5. dodge()      -> computes best rudder/speed command per active threat track
    6. say_turn()   -> formats the highest-threat track + dodge into a spoken phrase
    7. tick()       -> enforces once-per-fan, turn-change, and 6 s repeat gates -> audio_out
    """
    # 1. Extract red minimap pixels and subtract persistent ship-name spans
    raw_red, wide_runs = extract_red_and_runs(frame_rgb)
    clean_red = name_tracker.update_and_subtract(raw_red, wide_runs)
    dots_xy = dots(clean_red)  # -> list of (x_px, y_px)

    # 2. Match current dots to active tracks and update linear map fit (vx, vy)
    matched_ids, leftover_dots = line(
        tracks=tracks,
        dots_xy=dots_xy,
        own_xy=own_xy,
        m_per_px=m_per_px,
        now_s=now_s,
    )

    # 3. Coast un-matched tracks for <= 2.0 s; prune stale or passed tracks
    tracks = coast(
        tracks=tracks,
        matched_ids=matched_ids,
        own_xy=own_xy,
        own_hdg_deg=own_hdg_deg,
        m_per_px=m_per_px,
        now_s=now_s,
    )

    # 4. Initialize new tracks on unassociated dots (assume aimed at own_xy at first sight)
    tracks = first_sight(
        tracks=tracks,
        leftover_dots=leftover_dots,
        own_xy=own_xy,
        own_hdg_deg=own_hdg_deg,
        m_per_px=m_per_px,
        now_s=now_s,
    )

    # 5. Evaluate closest point of approach and optimal turn for each active track
    evasion_plans = dodge(
        tracks=tracks,
        own_xy=own_xy,
        own_hdg_deg=own_hdg_deg,
        own_speed_kts=own_speed_kts,
        ship_specs=ship_specs,
        m_per_px=m_per_px,
    )

    # 6. Pick top threat and build candidate callout (danger side first, turn when proven)
    candidate_call = say_turn(
        tracks=tracks,
        evasion_plans=evasion_plans,
        own_hdg_deg=own_hdg_deg,
    )

    # 7. Gate speech (speak fan once, re-speak only on turn change, 6 s cooldown)
    spoken_line, speech_state = tick(
        candidate_call=candidate_call,
        tracks=tracks,
        speech_state=speech_state,
        now_s=now_s,
    )

    return spoken_line, tracks, speech_state

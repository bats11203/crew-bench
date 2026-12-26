import math
import cv2
import numpy as np


def find_own_ship(minimap: np.ndarray) -> tuple[float, float] | None:
  """Locate the white own-ship arrow center (ox, oy) in a 343x343 BGR minimap.

  Returns (ox, oy) or None if not cleanly found.
  """
  if minimap is None or minimap.shape[:2] != (343, 343):
    return None

  bgr = minimap.astype(np.int16)
  c_min = np.min(bgr, axis=2)
  c_max = np.max(bgr, axis=2)

  # Pure bright white icon: high minimum channel + low color spread (rejects yellow/teal/red icons)
  white_mask = ((c_min >= 210) & ((c_max - c_min) <= 28)).astype(
      np.uint8
  ) * 255

  # Mask out outer 20 px border where grid letters/numbers ('A'..'J', '1'..'10') sit
  white_mask[:20, :] = 0
  white_mask[-20:, :] = 0
  white_mask[:, :20] = 0
  white_mask[:, -20:] = 0

  contours, _ = cv2.findContours(
      white_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
  )
  candidates = []
  for cnt in contours:
    area = cv2.contourArea(cnt)
    # Own-ship arrow is compact (~35 to 220 px^2); grid lines are thin/long
    if 30.0 <= area <= 230.0:
      x, y, w, h = cv2.boundingRect(cnt)
      if 5 <= w <= 24 and 5 <= h <= 24:
        m = cv2.moments(cnt)
        if m["m00"] > 0:
          candidates.append((area, m["m10"] / m["m00"], m["m01"] / m["m00"]))

  if len(candidates) != 1:
    # Return None if missing or ambiguous (e.g., overlapping another white HUD element)
    return None

  _, ox, oy = candidates[0]
  return float(ox), float(oy)


def island_ahead(
    minimap: np.ndarray,
    heading: float | None,
    speed: float | None,
    meters_per_px: float = 105.0,  # Default: 36 km map (36000 / 343 = 104.96 m/px)
    max_seconds: float = 45.0,
) -> float | None:
  """Compute seconds until own ship touches land on present course, or None.

  Args:
      minimap: 343x343 BGR minimap cutout at 1080p.
      heading: Ship bow heading in degrees (0 = North/UP, clockwise positive).
      speed: Present ship speed in knots (returns None if <= 1.0 kt or None).
      meters_per_px: Map scale in meters per minimap pixel (default 105.0 for 36
        km map).
      max_seconds: Maximum lookahead horizon in seconds (default 45.0 s).

  Returns:
      Seconds until grounding (float, rounded to 0.1 s), or None if water is
      clear / unsure.
  """
  if minimap is None or minimap.shape[:2] != (343, 343):
    return None
  if heading is None or speed is None or speed <= 1.0 or meters_per_px <= 10.0:
    return None

  pos = find_own_ship(minimap)
  if pos is None:
    return None
  ox, oy = pos

  # In-game speed scale: ~2.6 m/s per knot (SEEN in briefing Section 10)
  speed_mps = float(speed) * 2.6
  max_dist_m = speed_mps * float(max_seconds)
  max_dist_px = max_dist_m / float(meters_per_px)

  # Unit forward vector (0 deg = UP -> dx=0, dy=-1) and starboard normal vector
  rad = math.radians(float(heading))
  fx, fy = math.sin(rad), -math.cos(rad)
  sx, sy = math.cos(rad), math.sin(rad)

  # Classify pixels: dark blue water vs. grey-brown island + pale shore outline
  bgr = minimap.astype(np.int16)
  b, g, r = bgr[:, :, 0], bgr[:, :, 1], bgr[:, :, 2]
  luma = 0.299 * r + 0.587 * g + 0.114 * b

  # Water has clear blue dominance (B - R >= 18) and is not bright shoreline
  is_water = (b - r >= 18) & (luma < 145.0)
  is_land = ~is_water

  # Cast 3 parallel rays (centerline + port/starboard hull edges at +/- 14 meters)
  half_beam_px = 14.0 / float(meters_per_px)
  lateral_offsets = (0.0, -half_beam_px, half_beam_px)

  # Start ray 12 px ahead of ship center so own white arrow pixels are never hit
  start_px = 12.0
  end_px = min(max_dist_px, 310.0)
  if end_px <= start_px:
    return None

  best_hit_px: float | None = None
  steps = int(math.ceil((end_px - start_px) * 2.0))  # 0.5 px step resolution

  for lat in lateral_offsets:
    rx0 = ox + lat * sx
    ry0 = oy + lat * sy
    consec_land = 0

    for i in range(steps + 1):
      d = start_px + 0.5 * i
      px = int(round(rx0 + d * fx))
      py = int(round(ry0 + d * fy))

      # Stop ray cleanly at playable map border
      if not (18 <= px < 325 and 18 <= py < 325):
        break

      if is_land[py, px]:
        consec_land += 1
        # Require 2 consecutive pixels (>= 1 px thick) to ignore thin 1-px range circles/grid lines
        if consec_land >= 2:
          hit_d = d - 0.5
          if best_hit_px is None or hit_d < best_hit_px:
            best_hit_px = hit_d
          break
      else:
        consec_land = 0

  if best_hit_px is None:
    return None

  # Subtract ~100 m (half ship length) so timer measures bow-touch, not center-touch
  bow_dist_m = max(0.0, best_hit_px * float(meters_per_px) - 100.0)
  seconds_to_land = bow_dist_m / speed_mps
  return round(seconds_to_land, 1)

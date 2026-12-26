import math
import cv2
import numpy as np


def _extract_red_dots(minimap: np.ndarray) -> list[tuple[float, float]]:
  """Extract compact red icon/torpedo centroids (x, y) from a 343x343 BGR minimap,

  rejecting capture rings and horizontal red ship-name text strings.
  """
  bgr = minimap.astype(np.int16)
  b, g, r = bgr[:, :, 0], bgr[:, :, 1], bgr[:, :, 2]

  # Strong red markers (enemy ships, torpedoes, planes)
  red_u8 = (((r - g) >= 30) & ((r - b) >= 30) & (r >= 95)).astype(
      np.uint8
  ) * 255

  # Merge horizontal red ship-name letters ('SHIMAKAZE') into wide bars so they drop out
  horiz_bar = cv2.dilate(red_u8, np.ones((1, 9), dtype=np.uint8), iterations=1)
  num_h, labels_h, stats_h, _ = cv2.connectedComponentsWithStats(
      horiz_bar, connectivity=8
  )

  text_mask = np.zeros_like(red_u8)
  for lbl in range(1, num_h):
    w = stats_h[lbl, cv2.CC_STAT_WIDTH]
    h = stats_h[lbl, cv2.CC_STAT_HEIGHT]
    # Horizontal ship-name bars are wide (>= 14 px) and elongated
    if w >= 14 and (w / max(h, 1)) >= 2.1:
      text_mask[labels_h == lbl] = 255

  clean_red = cv2.bitwise_and(red_u8, cv2.bitwise_not(text_mask))

  # Find compact individual dots/smears (area 3..45 px^2 -> excludes large red capture circles)
  num, labels, stats, centroids = cv2.connectedComponentsWithStats(
      clean_red, connectivity=8
  )
  dots: list[tuple[float, float]] = []
  for lbl in range(1, num):
    area = stats[lbl, cv2.CC_STAT_AREA]
    w = stats[lbl, cv2.CC_STAT_WIDTH]
    h = stats[lbl, cv2.CC_STAT_HEIGHT]
    if 3 <= area <= 45 and w <= 11 and h <= 11:
      cx, cy = centroids[lbl]
      dots.append((float(cx), float(cy)))

  return dots


def movers(
    prev: np.ndarray,
    now: np.ndarray,
    seconds: float,
    m_per_px: float = 87.5,
    min_speed_mps: float = 25.0,
    max_speed_mps: float = 240.0,
) -> list[tuple[float, float, float, float]] | None:
  """Find red dots that moved between two 343x343 BGR minimap frames.

  Args:
      prev: Earlier 343x343 BGR minimap frame.
      now: Current 343x343 BGR minimap frame.
      seconds: Elapsed time between prev and now (recommend 0.5 to 1.5 s).
      m_per_px: Map scale in meters per pixel (e.g., 87.5 for 30 km, 122.4 for
        42 km).
      min_speed_mps: Minimum speed in m/s to count as moving (rejects static
        jitter).
      max_speed_mps: Maximum speed in m/s (caps out fast aircraft above ~240
        m/s).

  Returns:
      List of (x, y, speed_mps, heading_deg) for each matched mover in `now`,
      where heading_deg is world compass direction (0 = North/UP, + =
      clockwise),
      or None if inputs are invalid.
  """
  if prev is None or now is None:
    return None
  if prev.shape[:2] != (343, 343) or now.shape[:2] != (343, 343):
    return None
  if seconds <= 0.1 or seconds > 5.0 or m_per_px <= 10.0:
    return None

  dots_prev = _extract_red_dots(prev)
  dots_now = _extract_red_dots(now)
  if not dots_prev or not dots_now:
    return []

  min_px = max(1.0, (float(min_speed_mps) * float(seconds)) / float(m_per_px))
  max_px = (float(max_speed_mps) * float(seconds)) / float(m_per_px)

  # Build candidate pairs (dist_px, idx_prev, idx_now) within plausible pixel step
  candidates: list[tuple[float, int, int]] = []
  for i, (x1, y1) in enumerate(dots_prev):
    for j, (x2, y2) in enumerate(dots_now):
      d_px = math.hypot(x2 - x1, y2 - y1)
      if min_px <= d_px <= max_px:
        candidates.append((d_px, i, j))

  # Greedy shortest-displacement one-to-one matching
  candidates.sort(key=lambda item: item[0])
  used_prev: set[int] = set()
  used_now: set[int] = set()
  results: list[tuple[float, float, float, float]] = []

  for d_px, i, j in candidates:
    if i in used_prev or j in used_now:
      continue
    used_prev.add(i)
    used_now.add(j)

    x1, y1 = dots_prev[i]
    x2, y2 = dots_now[j]
    speed_mps = (d_px * float(m_per_px)) / float(seconds)
    # World compass heading (0 = North/UP, + = clockwise)
    heading_deg = math.degrees(math.atan2(x2 - x1, -(y2 - y1))) % 360.0

    results.append((
        round(x2, 1),
        round(y2, 1),
        round(speed_mps, 1),
        round(heading_deg, 1),
    ))

  return results

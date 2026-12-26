import math
import cv2
import numpy as np


def extract_smear_candidates_y(
    minimap_bgr: np.ndarray,
    land_mask: np.ndarray | None = None,
) -> list[tuple[float, float]]:
  """Find small red torpedo dots/smears (2..36 px^2) using full-res luma (Y) top-hat first,

  followed by a gentle chroma tie-breaker (Cr > Cb) that survives 4:2:0 color washout.
  """
  if minimap_bgr is None or minimap_bgr.shape[:2] != (343, 343):
    return []

  # Convert to YCrCb: Y = full-res brightness, Cr = red-diff (V), Cb = blue-diff (U)
  ycrcb = cv2.cvtColor(minimap_bgr, cv2.COLOR_BGR2YCrCb)
  y_plane = ycrcb[:, :, 0]
  cr_plane = ycrcb[:, :, 1].astype(np.int16)
  cb_plane = ycrcb[:, :, 2].astype(np.int16)

  # 1. Local brightness spike (top-hat with 9x9 kernel isolates 2..5 px dots/smears)
  kernel9 = np.ones((9, 9), dtype=np.uint8)
  tophat = cv2.morphologyEx(y_plane, cv2.MORPH_TOPHAT, kernel9)

  # Adaptive threshold: bright local spike over surrounding water
  bright_spikes = tophat >= 24

  # 2. Gentle red-over-blue chroma gate (survives heavy 4:2:0 capture-card washout)
  # Pure white/blue water/cyan icons have Cr <= Cb; washed-out red keeps Cr > Cb + 4
  warm_chroma = (cr_plane - cb_plane) >= 5

  cand_u8 = (bright_spikes & warm_chroma).astype(np.uint8) * 255

  # Mask out static islands if provided
  if land_mask is not None and land_mask.shape == (343, 343):
    cand_u8[land_mask] = 0

  # Wipe horizontal ship-name text strings via 1x9 dilation
  horiz_bar = cv2.dilate(cand_u8, np.ones((1, 9), dtype=np.uint8), iterations=1)
  num_h, labels_h, stats_h, _ = cv2.connectedComponentsWithStats(
      horiz_bar, connectivity=8
  )
  text_mask = np.zeros_like(cand_u8)
  for lbl in range(1, num_h):
    w = stats_h[lbl, cv2.CC_STAT_WIDTH]
    h = stats_h[lbl, cv2.CC_STAT_HEIGHT]
    if w >= 14 and (w / max(h, 1)) >= 2.1:
      text_mask[labels_h == lbl] = 255

  clean = cv2.bitwise_and(cand_u8, cv2.bitwise_not(text_mask))

  # Extract compact dot/smear centroids (2..36 px^2)
  num, _, stats, centroids = cv2.connectedComponentsWithStats(
      clean, connectivity=8
  )
  pts: list[tuple[float, float]] = []
  for lbl in range(1, num):
    area = stats[lbl, cv2.CC_STAT_AREA]
    w = stats[lbl, cv2.CC_STAT_WIDTH]
    h = stats[lbl, cv2.CC_STAT_HEIGHT]
    if 2 <= area <= 36 and w <= 10 and h <= 10:
      pts.append((float(centroids[lbl][0]), float(centroids[lbl][1])))

  return pts

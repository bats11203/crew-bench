import cv2
import numpy as np


def _neutralize_cap_circles(bgr_f: np.ndarray) -> np.ndarray:
  """Detect translucent red/green capture circles and subtract their color tint

  so underlying islands and water test cleanly.
  """
  out = bgr_f.copy()
  b, g, r = out[:, :, 0], out[:, :, 1], out[:, :, 2]

  # Translucent red cap tint (R exceeds G and B) and green cap tint (G exceeds R and B)
  red_tint = ((r - g) > 22.0) & ((r - b) > 22.0)
  green_tint = ((g - r) > 18.0) & ((g - b) > 14.0)

  for mask in (red_tint, green_tint):
    u8 = mask.astype(np.uint8) * 255
    num, labels, stats, _ = cv2.connectedComponentsWithStats(u8, connectivity=8)
    for lbl in range(1, num):
      area = stats[lbl, cv2.CC_STAT_AREA]
      # Capture circles cover large disks (>= 800 px^2)
      if area >= 800:
        region = labels == lbl
        # Compare mean BGR inside cap disk against a 6-px ring immediately outside it
        dil = (
            cv2.dilate((region.astype(np.uint8) * 255), np.ones((13, 13))) > 0
        )
        rim = dil & (~region)
        if rim.sum() > 50:
          delta = out[region].mean(axis=0) - out[rim].mean(axis=0)
          out[region] = np.clip(out[region] - delta, 0.0, 255.0)

  return out


def land_mask_v2(minimap: np.ndarray) -> np.ndarray | None:
  """Extract boolean (343, 343) island mask:

  - Drops the 20-px border cut (keeps coastal edges)
  - Neutralizes red/green capture-circle tints first
  - Fills dark volcanic rock holes enclosed by pale shorelines
  """
  if minimap is None or minimap.shape[:2] != (343, 343):
    return None

  clean_bgr = _neutralize_cap_circles(minimap.astype(np.float32))
  b, g, r = clean_bgr[:, :, 0], clean_bgr[:, :, 1], clean_bgr[:, :, 2]
  luma = 0.299 * r + 0.587 * g + 0.114 * b

  # Pure white UI text / range rings / ship icons
  c_min = np.minimum(np.minimum(b, g), r)
  is_white_ui = (c_min > 180.0) & (np.abs(r - b) < 14.0)

  # Deep ocean water has clear blue dominance (B - R >= 14)
  is_blue_water = (b - r) >= 14.0

  # Island pixels: non-blue, non-white-UI terrain (lower luma floor to 22 for dark rock)
  raw_land = (
      (~is_blue_water) & (~is_white_ui) & (luma >= 22.0) & (luma <= 215.0)
  )
  u8 = raw_land.astype(np.uint8) * 255

  # Close shoreline outlines and fill interior dark-rock holes
  closed = cv2.morphologyEx(
      u8, cv2.MORPH_CLOSE, np.ones((5, 5), dtype=np.uint8), iterations=1
  )

  # Fill enclosed holes inside each island contour
  contours, _ = cv2.findContours(
      closed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
  )
  filled = np.zeros((343, 343), dtype=np.uint8)
  for cnt in contours:
    if cv2.contourArea(cnt) >= 28.0:
      cv2.drawContours(filled, [cnt], -1, 255, thickness=cv2.FILLED)

  return filled > 0

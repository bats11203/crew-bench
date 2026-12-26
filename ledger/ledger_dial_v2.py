import cv2
import numpy as np


def _build_hull_bank(size: int = 136, step_deg: int = 3) -> np.ndarray:
  """Pre-build a (360/step_deg, size*size) float32 template bank of the hollow ship outline.

  Drawn once at import time (~2 ms): 110 px long x 30 px wide, pointed bow (UP),
  flat stern.
  """
  cx = cy = size // 2
  # Base polygon at 0 deg (pointing UP): pointed bow, parallel mid-hull, flat stern
  pts = np.array(
      [
          [cx, cy - 55],  # pointed bow tip (top)
          [cx + 12, cy - 28],  # starboard forward shoulder
          [cx + 15, cy + 20],  # starboard mid-beam
          [cx + 12, cy + 55],  # starboard flat stern corner
          [cx - 12, cy + 55],  # port flat stern corner
          [cx - 15, cy + 20],  # port mid-beam
          [cx - 12, cy - 28],  # port forward shoulder
      ],
      dtype=np.int32,
  )

  base = np.zeros((size, size), dtype=np.uint8)
  # Thin 2 px white outline matching the see-through hull icon
  cv2.polylines(base, [pts], isClosed=True, color=255, thickness=2)

  angles = np.arange(0, 360, step_deg, dtype=np.float32)
  bank = np.empty((len(angles), size * size), dtype=np.float32)

  for i, ang in enumerate(angles):
    # Negative angle in getRotationMatrix2D rotates clockwise
    M = cv2.getRotationMatrix2D((cx, cy), -float(ang), 1.0)
    rot = cv2.warpAffine(base, M, (size, size), flags=cv2.INTER_NEAREST)
    vec = rot.ravel().astype(np.float32)
    norm = np.linalg.norm(vec)
    bank[i] = vec / norm if norm > 0 else vec

  return bank


# Pre-computed once at module load: shape (120, 18496) -> ~8.8 MB RAM, < 0.3 ms per lookup
_STEP_DEG = 3
_HULL_SIZE = 136
_HULL_ANGLES = np.arange(0, 360, _STEP_DEG, dtype=np.float32)
_HULL_BANK = _build_hull_bank(_HULL_SIZE, _STEP_DEG)


def cone_width(dial: np.ndarray) -> float | None:
  """Measure camera view-cone angular width (degrees) on a 200x200 BGR dial cutout.

  Uses teal tint: 0.5*(B + G) - R, camera straight UP (0 deg). Allows 4 to 120
  deg.
  """
  if dial is None or dial.shape[:2] != (200, 200):
    return None

  bgr = dial.astype(np.float32)
  # Teal signal: high Blue + Green relative to Red
  teal = 0.5 * (bgr[:, :, 0] + bgr[:, :, 1]) - bgr[:, :, 2]

  # Sample annular band inside cone, clear of outer ring (r = 88..98) and central text
  angles = np.arange(-180.0, 180.0, 1.0)  # 0 deg = straight UP
  rad = np.deg2rad(angles)
  radii = np.arange(46.0, 84.0, 2.0)

  xs = np.round(100.0 + np.outer(radii, np.sin(rad))).astype(np.int32)
  ys = np.round(100.0 - np.outer(radii, np.cos(rad))).astype(np.int32)

  profile = teal[ys, xs].mean(axis=0)  # 360-element angular teal profile

  # Background reference from side/rear sectors (|angle| >= 110 deg)
  bg_mask = np.abs(angles) >= 110.0
  bg_med = float(np.median(profile[bg_mask]))
  bg_std = float(np.std(profile[bg_mask]))

  # Look for teal peak near straight UP (-12..+12 deg)
  center_idx = 180
  peak = float(profile[center_idx - 10 : center_idx + 11].max())
  contrast = peak - bg_med

  # Require clear teal rise over background
  if contrast < max(8.0, 2.5 * bg_std):
    return None

  thresh = bg_med + 0.45 * contrast

  # Walk left and right from 0 deg while teal signal stays above threshold
  left = center_idx
  while left > 55 and profile[left] >= thresh:
    left -= 1

  right = center_idx
  while right < 305 and profile[right] >= thresh:
    right += 1

  width_deg = float(right - left)
  if not (4.0 <= width_deg <= 120.0):
    return None

  return round(width_deg, 1)


def _hull_angle_deg(dial: np.ndarray) -> float | None:
  """Match the 110x30 thin white hull outline across 120 angles (3 deg steps) in < 0.3 ms."""
  half = _HULL_SIZE // 2  # 68 -> crop [32:168, 32:168] around (100, 100)
  crop = dial[100 - half : 100 + half, 100 - half : 100 + half].astype(
      np.float32
  )

  b, g, r = crop[:, :, 0], crop[:, :, 1], crop[:, :, 2]

  # White/cyan hull outline filter: high brightness AND low red-minus-blue (rejects orange gun marks!)
  luma = 0.299 * r + 0.587 * g + 0.114 * b
  orange_excess = r - b
  white_edge = (luma > 165.0) & (orange_excess < 35.0)

  # Dilate by 1 px (3x3) so slight 1-2 px outline thickness differences still overlap cleanly
  edge_u8 = white_edge.astype(np.uint8) * 255
  edge_dilated = cv2.dilate(edge_u8, np.ones((3, 3), dtype=np.uint8))

  vec = edge_dilated.ravel().astype(np.float32)
  norm = np.linalg.norm(vec)
  if norm < 1e-3:
    return None
  vec /= norm

  # Single BLAS matrix-vector multiply scores all 120 angles at once
  scores = _HULL_BANK @ vec
  best_idx = int(np.argmax(scores))
  best_score = float(scores[best_idx])

  # Reject noisy/occluded dials where best template match is weak
  if best_score < 0.28:
    return None

  # Check bow-vs-stern discrimination: best angle must beat its 180-deg opposite
  opp_idx = (best_idx + len(_HULL_ANGLES) // 2) % len(_HULL_ANGLES)
  if (best_score - float(scores[opp_idx])) < 0.015:
    return None

  ang = float(_HULL_ANGLES[best_idx])
  if ang > 180.0:
    ang -= 360.0
  return ang


def turn_rate(
    dial1: np.ndarray, dial2: np.ndarray, seconds: float
) -> float | None:
  """Compute ship turn rate in deg/sec (+ = starboard/right, - = port/left).

  Subtracts camera rotation measured from the outer 'N' compass ring at r =
  88..98 px.
  """
  if (
      dial1 is None
      or dial2 is None
      or dial1.shape[:2] != (200, 200)
      or dial2.shape[:2] != (200, 200)
  ):
    return None
  if seconds <= 0.02 or seconds > 5.0:
    return None

  h1 = _hull_angle_deg(dial1)
  h2 = _hull_angle_deg(dial2)
  if h1 is None or h2 is None:
    return None

  d_hull_cam = (h2 - h1 + 180.0) % 360.0 - 180.0

  # Outer 'N' compass ring sits at radius 88..98 px
  g1 = cv2.cvtColor(dial1, cv2.COLOR_BGR2GRAY).astype(np.float32)
  g2 = cv2.cvtColor(dial2, cv2.COLOR_BGR2GRAY).astype(np.float32)

  polar1 = cv2.warpPolar(
      g1, (100, 360), (100.0, 100.0), 100.0, cv2.WARP_POLAR_LINEAR
  )
  polar2 = cv2.warpPolar(
      g2, (100, 360), (100.0, 100.0), 100.0, cv2.WARP_POLAR_LINEAR
  )

  ring1 = polar1[:, 88:99]
  ring2 = polar2[:, 88:99]

  (_, dy), response = cv2.phaseCorrelate(ring1, ring2)
  if response < 0.25:
    return None

  d_cam_world = -float(dy)
  if d_cam_world > 180.0:
    d_cam_world -= 360.0
  elif d_cam_world < -180.0:
    d_cam_world += 360.0

  d_ship_world = (d_hull_cam + d_cam_world + 180.0) % 360.0 - 180.0
  rate = d_ship_world / float(seconds)

  if abs(rate) > 18.0:
    return None

  return round(rate, 2)

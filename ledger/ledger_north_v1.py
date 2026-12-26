import cv2
import numpy as np

def _build_n_template() -> np.ndarray:
  """Build a crisp 11x11 radial 'N' glyph template (oriented upright along the ring radius)."""
  tmpl = np.zeros((11, 11), dtype=np.float32)
  # Left vertical bar, diagonal stroke, right vertical bar
  tmpl[1:10, 2:4] = 1.0
  tmpl[1:10, 7:9] = 1.0
  for k in range(7):
    tmpl[2 + k, 3 + k // 2] = 1.0
    tmpl[2 + k, 4 + k // 2] = 1.0
  tmpl -= tmpl.mean()
  norm = np.linalg.norm(tmpl)
  return tmpl / norm if norm > 0 else tmpl

_N_TMPL = _build_n_template()

def find_north_deg(dial: np.ndarray) -> float | None:
  """Find North ('N') angle in degrees (-180..+180, 0 = straight UP, + = clockwise)

  on the outer ring (r = 86..99) of a 200x200 BGR dial cutout.
  Uses 1D angular median subtraction to strip white ocean foam behind the ring.
  """
  if dial is None or dial.shape[:2] != (200, 200):
    return None

  # Use min(B, G, R) so white 'N' and white foam stand out, while colored icons drop
  w_img = np.min(dial, axis=2).astype(np.float32)

  # Sample polar strip: 360 angles (-180..+179 deg, 0 = UP), 13 radii (r = 87..99 px)
  angles = np.arange(-180.0, 180.0, 1.0)
  rad = np.deg2rad(angles)
  radii = np.arange(87.0, 100.0, 1.0)  # outer -> inner or inner -> outer

  # Map radii from outer (99) to inner (87) so row 0 is top of 'N' and row 12 is bottom of 'N'
  radii_top_down = radii[::-1]
  xs = np.round(100.0 + np.outer(radii_top_down, np.sin(rad))).astype(np.int32)
  ys = np.round(100.0 - np.outer(radii_top_down, np.cos(rad))).astype(np.int32)

  strip = w_img[ys, xs]  # shape (13, 360)

  # Pad horizontally (wrap around 360 deg) and subtract 25-deg median to erase wide white foam
  pad = 12
  padded = np.pad(strip, ((0, 0), (pad, pad)), mode="wrap")
  # Compute local baseline along angular axis via 1D sliding median
  bg = np.median(
      np.lib.stride_tricks.sliding_window_view(padded, 2 * pad + 1, axis=1),
      axis=-1,
  )
  high_pass = np.maximum(0.0, strip - bg)

  # Also subtract the thin circular ring line itself (row-wise median across all 360 deg)
  ring_line = np.median(high_pass, axis=1, keepdims=True)
  glyph_band = np.maximum(0.0, high_pass - ring_line)

  # Slide 11x11 'N' template across wrapped 360-deg band
  g_pad = np.pad(glyph_band, ((0, 0), (5, 5)), mode="wrap")
  res = cv2.matchTemplate(g_pad, _N_TMPL, cv2.TM_CCOEFF_NORMED)  # shape (3, 360)
  col_scores = res.max(axis=0)

  best_idx = int(np.argmax(col_scores))
  best_score = float(col_scores[best_idx])

  # Require clear correlation peak over second-best non-adjacent peak
  masked_scores = col_scores.copy()
  for offset in range(-10, 11):
    masked_scores[(best_idx + offset) % 360] = -1.0
  second_score = float(masked_scores.max())

  if best_score < 0.42 or (best_score - second_score) < 0.06:
    return None

  return float(angles[best_idx])

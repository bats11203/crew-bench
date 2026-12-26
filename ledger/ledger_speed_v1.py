import cv2
import numpy as np

# Patch origin in 1080p screen space: x0 = 240, y0 = 885 (shape: 150 H x 110 W x 3 BGR)
_X0 = 240
_Y0 = 885

# Exact label centers in 1080p -> local patch coords (x = 264 - 240 = 24)
_ORDERS = [
    ("FULL", 903 - _Y0, 1.00),  # local y = 18
    ("3/4", 926 - _Y0, 0.75),  # local y = 41
    ("1/2", 949 - _Y0, 0.50),  # local y = 64
    ("1/4", 972 - _Y0, 0.25),  # local y = 87
    ("STOP", 995 - _Y0, 0.00),  # local y = 110
    ("REV", 1018 - _Y0, -0.25),  # local y = 133 (FULL astern)
]


def speed_ladder(
    patch: np.ndarray,
    digit_templates: dict[str, np.ndarray] | None = None,
) -> tuple[str | None, float | None, float | None]:
  """Read engine order, sliding arrow's share of top speed, and digital knots.

  Args:
      patch: BGR cutout from 1080p screen, x=240..350 (W=110), y=885..1035
        (H=150).
      digit_templates: Optional dict mapping '0'..'9' (and '.') to uint8 glyph
        templates
                       (height ~13 px, min-channel binarized). If None, returns
                       None for knots.

  Returns:
      (order, share, knots) — each element is None when uncertain.
      - order: "FULL", "3/4", "1/2", "1/4", "STOP", or "REV"
      - share: float in [-0.25, 1.00] from arrow tip height (0.0 at STOP y=995,
      1.0 at FULL y=903)
      - knots: float speed read beside arrow, or None if templates not
      loaded/unsure
  """
  if patch is None or patch.shape[:2] != (150, 110):
    return None, None, None

  # Darkest of (B, G, R): pure white text stays high (~180-237),
  # while orange STOP highlight (low B) and blue-green ocean glare (low R) drop away!
  white_core = np.min(patch, axis=2)

  # --- 1. Read commanded engine order (labels centered at local x = 24, box 37x18) ---
  order: str | None = None
  scores: list[tuple[float, str]] = []
  half_w, half_h = 18, 9  # 37x18 box around local x=24

  for name, ly, _ in _ORDERS:
    box = white_core[ly - half_h : ly + half_h + 1, 24 - half_w : 24 + half_w + 1]
    # Use 95th percentile (top ~33 brightest stroke pixels) so thin font strokes stand out
    peak_val = float(np.percentile(box, 95))
    scores.append((peak_val, name))

  scores.sort(reverse=True)
  best_val, best_name = scores[0]
  second_val = scores[1][0]

  # Chosen label reaches 180..237 while others stay 100..178; require clear gap
  if best_val >= 178.0 and (best_val - second_val) >= 12.0:
    order = best_name

  # --- 2. Find sliding arrow tip at screen x = 285 -> local x = 45 (band x = 41..50) ---
  # Arrow slides between FULL (local y = 18) and FULL astern (local y = 133)
  y_top, y_bot = 10, 141
  arrow_strip = white_core[y_top:y_bot, 41:51]  # shape (131, 10)

  # Each row's peak white-core value along the arrow column
  row_signal = arrow_strip.max(axis=1).astype(np.float32)
  # Smooth vertically over 5 px to center on the ~13 px high arrow/digit row
  kernel = np.ones(5, dtype=np.float32) / 5.0
  row_smooth = np.convolve(row_signal, kernel, mode="same")

  bg_med = float(np.median(row_smooth))
  bg_std = float(np.std(row_smooth))
  peak_row = int(np.argmax(row_smooth))
  peak_sig = float(row_smooth[peak_row])

  share: float | None = None
  arrow_ly: int | None = None

  if (peak_sig - bg_med) >= max(25.0, 2.5 * bg_std) and peak_sig >= 165.0:
    arrow_ly = y_top + peak_row
    # Map local y linearly: y=18 (screen 903) -> 1.00, y=110 (screen 995) -> 0.00
    # Scale = 92.0 px between STOP (995) and FULL (903); astern goes down to -0.25 at y=133
    raw_share = (110.0 - float(arrow_ly)) / 92.0
    if -0.30 <= raw_share <= 1.05:
      share = round(max(-0.25, min(1.00, raw_share)), 3)

  # --- 3. Read digital knots at screen x = 294..320 -> local x = 54..80, ~13 px high ---
  knots: float | None = None
  if arrow_ly is not None and digit_templates:
    r_y1 = max(0, arrow_ly - 8)
    r_y2 = min(150, arrow_ly + 9)
    # Pad slightly around local x = 54..80 (51..84) for safety
    num_crop = white_core[r_y1:r_y2, 51:84]
    knots = _match_digits(num_crop, digit_templates)

  return order, share, knots


def _match_digits(
    num_crop: np.ndarray, templates: dict[str, np.ndarray]
) -> float | None:
  """Slide single-digit templates ('0'..'9', '.') across the ~17x33 white_core crop."""
  if num_crop.shape[0] < 11 or num_crop.shape[1] < 12:
    return None

  hits: list[tuple[int, str]] = []
  for ch, tmpl in templates.items():
    th, tw = tmpl.shape[:2]
    if th > num_crop.shape[0] or tw > num_crop.shape[1]:
      continue
    res = cv2.matchTemplate(num_crop, tmpl, cv2.TM_CCOEFF_NORMED)
    # Find local horizontal peaks above 0.78 confidence
    col_scores = res.max(axis=0)
    for x in range(len(col_scores)):
      val = float(col_scores[x])
      if val >= 0.78:
        left_ok = x == 0 or val >= col_scores[x - 1]
        right_ok = x == len(col_scores) - 1 or val > col_scores[x + 1]
        if left_ok and right_ok:
          hits.append((x, ch))

  if not hits:
    return None

  # Sort left-to-right and suppress overlapping hits within 4 px
  hits.sort(key=lambda item: item[0])
  deduped: list[str] = []
  last_x = -10
  for x, ch in hits:
    if (x - last_x) >= 4:
      deduped.append(ch)
      last_x = x

  text = "".join(deduped)
  try:
    val = float(text)
    if 0.0 <= val <= 55.0:  # Sanity bound for WoWs ship speeds
      return round(val, 1)
  except ValueError:
    pass
  return None

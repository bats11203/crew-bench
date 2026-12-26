import math


def bearing(
    x: float, cone: float, hull: float, screen_width: int = 1920
) -> float | None:
  """Compute torpedo bearing in degrees from the ship's BOW (-180..+180, minus = port).

  Args:
      x: Marker horizontal pixel position on screen (0 .. screen_width).
      cone: Horizontal field-of-view angle in degrees (from cone_width, e.g.
        7..100).
      hull: Ship bow angle in degrees clockwise from straight UP (-180..+180).
      screen_width: Screen width in pixels (default 1920).

  Returns:
      Bow-relative bearing in [-180.0, +180.0] (negative = port, positive =
      starboard),
      or None if inputs are invalid.
  """
  if x is None or cone is None or hull is None:
    return None
  if not (0.0 <= x <= float(screen_width)) or not (2.0 <= cone <= 150.0):
    return None

  half_w = screen_width / 2.0
  # Normalized horizontal screen offset (-1.0 at left edge, +1.0 at right edge)
  nx = (float(x) - half_w) / half_w

  # Exact perspective horizontal angle from camera centerline (- = left, + = right)
  half_fov_rad = math.radians(cone / 2.0)
  cam_angle_deg = math.degrees(math.atan(nx * math.tan(half_fov_rad)))

  # Camera is at -hull relative to the bow; add camera-relative marker angle
  rel_bow = (cam_angle_deg - float(hull) + 180.0) % 360.0 - 180.0
  return round(rel_bow, 1)

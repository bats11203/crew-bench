import argparse
import csv
import math
import os
import cv2
import numpy as np

MINIMAP_X0, MINIMAP_X1 = 1572, 1915
MINIMAP_Y0, MINIMAP_Y1 = 732, 1075
MINIMAP_PX = 343
TORP_BGR = np.array([50.0, 50.0, 167.0], dtype=np.float32)  # B50 G50 R167
MPS_PER_KNOT = 2.6


def load_own_csv(csv_path):
    """Load own ship track: time, x, y, heading, knots."""
    rows = []
    with open(csv_path, "r", newline="") as f:
        reader = csv.DictReader(f)
        for r in reader:
            rows.append((
                float(r["time"]),
                float(r["x"]),
                float(r["y"]),
                float(r["heading"]),
                float(r["knots"]),
            ))
    rows.sort(key=lambda item: item[0])
    return rows


def interp_own(rows, t):
    """Linearly interpolate (x, y, heading_deg, knots) at timestamp t."""
    if not rows:
        return 171.5, 171.5, 0.0, 30.0
    if t <= rows[0][0]:
        return rows[0][1], rows[0][2], rows[0][3], rows[0][4]
    if t >= rows[-1][0]:
        return rows[-1][1], rows[-1][2], rows[-1][3], rows[-1][4]

    lo, hi = 0, len(rows) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if rows[mid][0] <= t:
            lo = mid
        else:
            hi = mid

    t0, x0, y0, h0, k0 = rows[lo]
    t1, x1, y1, h1, k1 = rows[hi]
    u = (t - t0) / max(1e-6, t1 - t0)
    x = x0 + (x1 - x0) * u
    y = y0 + (y1 - y0) * u
    dh = ((h1 - h0 + 180.0) % 360.0) - 180.0
    h = (h0 + dh * u) % 360.0
    k = k0 + (k1 - k0) * u
    return x, y, h, k


def intercept_course_rad(tx, ty, vt_mps, ox, oy, ohdg_deg, okts, mpp):
    """Course in radians (0 = North/-y, pi/2 = East/+x) for a torpedo at (tx, ty)
    to intercept own ship moving at (ohdg_deg, okts). Falls back to direct bearing if unsolvable.
    """
    rx = (ox - tx) * mpp
    ry = (oy - ty) * mpp
    hr = math.radians(ohdg_deg)
    vo_mps = okts * MPS_PER_KNOT
    vox = vo_mps * math.sin(hr)
    voy = -vo_mps * math.cos(hr)

    a = (vox * vox + voy * voy) - (vt_mps * vt_mps)
    b = 2.0 * (rx * vox + ry * voy)
    c = rx * rx + ry * ry

    t_hit = None
    if abs(a) < 1e-6:
        if abs(b) > 1e-6 and (-c / b) > 0:
            t_hit = -c / b
    else:
        disc = b * b - 4.0 * a * c
        if disc >= 0.0:
            sq = math.sqrt(disc)
            roots = [(-b - sq) / (2.0 * a), (-b + sq) / (2.0 * a)]
            pos = [r for r in roots if r > 0.1]
            if pos:
                t_hit = min(pos)

    if t_hit is not None:
        ix = rx + vox * t_hit
        iy = ry + voy * t_hit
        return math.atan2(ix, -iy) % (2.0 * math.pi)
    return math.atan2(rx, -ry) % (2.0 * math.pi)


def paint_torp_smear(img_f32, cx, cy, course_rad, alpha_peak=0.92):
    """Paint a sub-pixel oriented anisotropic Gaussian smear (~3 px across course,
    ~2 px along course) in minimap red (B50 G50 R167).
    """
    h, w, _ = img_f32.shape
    if cx < -4.0 or cx >= w + 4.0 or cy < -4.0 or cy >= h + 4.0:
        return

    x0 = max(0, int(math.floor(cx - 4.0)))
    x1 = min(w, int(math.ceil(cx + 5.0)))
    y0 = max(0, int(math.floor(cy - 4.0)))
    y1 = min(h, int(math.ceil(cy + 5.0)))
    if x1 <= x0 or y1 <= y0:
        return

    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    dx = xx - float(cx)
    dy = yy - float(cy)

    # Unit vector along course (0 = -y, pi/2 = +x) and perpendicular across course
    ux = math.sin(course_rad)
    uy = -math.cos(course_rad)
    px = -uy
    py = ux

    along = dx * ux + dy * uy
    across = dx * px + dy * py

    # FWHM ~ 2.0 px along (sigma = 0.85), FWHM ~ 3.0 px across (sigma = 1.27)
    sig_along = 0.85
    sig_across = 1.27
    w_mask = np.exp(
        -0.5 * ((along / sig_along) ** 2 + (across / sig_across) ** 2)
    ) * float(alpha_peak)

    alpha = w_mask[..., None]
    patch = img_f32[y0:y1, x0:x1]
    img_f32[y0:y1, x0:x1] = patch * (1.0 - alpha) + TORP_BGR * alpha


def generate_fans(duration_s, own_rows, map_km, seed=42):
    """Schedule synthetic 5-torpedo fans every 30 to 60 s across the recording."""
    rng = np.random.default_rng(seed)
    mpp = (float(map_km) * 1000.0) / float(MINIMAP_PX)
    fans = []
    fan_id = 0
    t_spawn = float(rng.uniform(4.0, 12.0))

    while t_spawn + 3.0 < duration_s:
        fan_id += 1
        ox, oy, ohdg, okts = interp_own(own_rows, t_spawn)
        knots = float(rng.uniform(62.0, 76.0))
        vt_mps = knots * MPS_PER_KNOT
        v_px_s = vt_mps / mpp

        # First seen 1.0 to 2.5 km from own ship, kept inside minimap margin
        for _ in range(40):
            dist_m = float(rng.uniform(1000.0, 2500.0))
            ang = float(rng.uniform(0.0, 2.0 * math.pi))
            cx = ox + (dist_m / mpp) * math.sin(ang)
            cy = oy - (dist_m / mpp) * math.cos(ang)
            if 16.0 <= cx <= MINIMAP_PX - 16.0 and 16.0 <= cy <= MINIMAP_PX - 16.0:
                break

        aimed_at_us = bool(fan_id % 2 == 1)  # exact 50/50 split
        base_course = intercept_course_rad(cx, cy, vt_mps, ox, oy, ohdg, okts, mpp)
        if not aimed_at_us:
            # Deflect by 22 to 55 deg left or right so fan passes ahead/astern for another ship
            sign = -1.0 if rng.random() < 0.5 else 1.0
            base_course = (base_course + sign * math.radians(float(rng.uniform(22.0, 55.0)))) % (2.0 * math.pi)

        # 5 torpedoes in a tight fan (spread ~2.2 deg between adjacent fish)
        spread_step = math.radians(float(rng.uniform(1.8, 2.8)))
        torps = []
        for idx in range(-2, 3):
            c_i = (base_course + idx * spread_step) % (2.0 * math.pi)
            # Small lateral stagger at unmasking so individual dots separate naturally
            perp_x = math.cos(base_course)
            perp_y = math.sin(base_course)
            sx = cx + idx * 0.65 * perp_x
            sy = cy + idx * 0.65 * perp_y
            torps.append((sx, sy, c_i))

        fans.append({
            "fan": fan_id,
            "t_start": t_spawn,
            "t_end": t_spawn + 20.0,
            "x0": cx,
            "y0": cy,
            "course_deg": math.degrees(base_course) % 360.0,
            "knots": knots,
            "v_px_s": v_px_s,
            "aimed": aimed_at_us,
            "torps": torps,
        })
        t_spawn += float(rng.uniform(30.0, 60.0))

    return fans


def paint_video(video_path, own_csv_path, out_dir, map_km, seed=42, sample_fps=4.0):
    if int(map_km) not in (24, 30, 36, 42, 48):
        raise ValueError("map_km must be one of 24, 30, 36, 42, 48")

    os.makedirs(out_dir, exist_ok=True)
    own_rows = load_own_csv(own_csv_path)

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise RuntimeError(f"Cannot open video: {video_path}")

    src_fps = cap.get(cv2.CAP_PROP_FPS) or 60.0
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    duration_s = total_frames / src_fps if total_frames > 0 else 600.0

    fans = generate_fans(duration_s, own_rows, map_km, seed=seed)

    # Write ground-truth CSV
    truth_path = os.path.join(out_dir, "truth.csv")
    with open(truth_path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["fan", "time_first_seen", "x", "y", "course", "knots", "aimed_at_us"])
        for fn in fans:
            writer.writerow([
                fn["fan"],
                f"{fn['t_start']:.3f}",
                f"{fn['x0']:.2f}",
                f"{fn['y0']:.2f}",
                f"{fn['course_deg']:.2f}",
                f"{fn['knots']:.2f}",
                int(fn["aimed"]),
            ])

    # Sample at 4.0 FPS (every 0.25 s) and save lossless PNG minimap crops
    step_s = 1.0 / float(sample_fps)
    next_sample_t = 0.0
    frame_idx = 0
    saved_idx = 0

    own_f = open(os.path.join(out_dir, "own_interp.csv"), "w", newline="")
    own_writer = csv.writer(own_f)
    own_writer.writerow(["frame", "time", "x", "y", "heading", "knots"])
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        t_now = frame_idx / src_fps
        frame_idx += 1

        if t_now + 1e-6 < next_sample_t:
            continue

        mp = frame[MINIMAP_Y0:MINIMAP_Y1, MINIMAP_X0:MINIMAP_X1].astype(np.float32)

        for fn in fans:
            if fn["t_start"] <= t_now <= fn["t_end"]:
                dt = t_now - fn["t_start"]
                dist_px = fn["v_px_s"] * dt
                for sx, sy, c_rad in fn["torps"]:
                    px = sx + dist_px * math.sin(c_rad)
                    py = sy - dist_px * math.cos(c_rad)
                    paint_torp_smear(mp, px, py, c_rad)

        out_png = os.path.join(out_dir, f"mp_{saved_idx:05d}_{t_now:07.3f}.png")
        cv2.imwrite(out_png, np.clip(mp, 0, 255).astype(np.uint8))
        ox, oy, ohdg, okts = interp_own(own_rows, t_now)
        own_writer.writerow([saved_idx, f"{t_now:.3f}", f"{ox:.2f}", f"{oy:.2f}", f"{ohdg:.2f}", f"{okts:.2f}"])
        saved_idx += 1
        next_sample_t += step_s

    cap.release()
    own_f.close()
    return saved_idx, len(fans), truth_path


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Paint synthetic minimap torpedo fans onto 1080p60 video.")
    p.add_argument("video", help="Input 1080p60 video path (no torpedoes)")
    p.add_argument("own_csv", help="CSV with columns: time,x,y,heading,knots")
    p.add_argument("out_dir", help="Output folder for 4 FPS PNG minimap frames and truth.csv")
    p.add_argument("--map-km", type=int, required=True, choices=[24, 30, 36, 42, 48])
    p.add_argument("--seed", type=int, default=42)
    args = p.parse_args()

    n_png, n_fans, t_csv = paint_video(args.video, args.own_csv, args.out_dir, args.map_km, args.seed)
    print(f"Wrote {n_png} PNGs and {n_fans} fans to {t_csv}")

"""Real-time 1080p60 HUD sender & receiver over <=1400-byte UDP datagrams (Job 104).
Standard library, OpenCV, and NumPy only.
"""

import argparse
import math
import socket
import struct
import time
import cv2
import numpy as np

# Exact 1080p HUD crop boxes: (x0, x1, y0, y1)
CROP_MINIMAP = (1572, 1915, 732, 1075)   # 343 x 343 x 3 = 352,947 bytes
CROP_DIAL = (20, 220, 860, 1060)         # 200 x 200 x 3 = 120,000 bytes
CROP_SPEED = (240, 350, 885, 1035)       # 150 high x 110 wide x 3 =  49,500 bytes
TOTAL_PAYLOAD_BYTES = (343 * 343 + 200 * 200 + 110 * 150) * 3  # 522,447 bytes

# Packet header: magic(4s), msg_type(B: 1=DATA, 2=ECHO_REQ, 3=ECHO_REP),
# pic_id(I), piece_idx(H), piece_count(H), send_ts_ns(Q), grab_us(I) -> 25 bytes
HDR_FMT = "!4sBIHHQI"
HDR_SIZE = struct.calcsize(HDR_FMT)
MAGIC = b"HUD1"
MAX_UDP_BYTES = 1400
MAX_CHUNK_BYTES = MAX_UDP_BYTES - HDR_SIZE  # 1375 bytes per datagram


def apply_capture_card_420(frame_1080p):
    """Apply 4:2:0 chroma subsampling to a full 1920x1080 (even-dimension) BGR frame
    BEFORE cutting HUD regions, matching real capture-card color behavior.
    """
    h, w = frame_1080p.shape[:2]
    if (h % 2) != 0 or (w % 2) != 0:
        raise ValueError(f"4:2:0 requires even dimensions, got {w}x{h}")
    yuv = cv2.cvtColor(frame_1080p, cv2.COLOR_BGR2YUV_I420)
    return cv2.cvtColor(yuv, cv2.COLOR_YUV2BGR_I420)


def pack_crops(frame_1080p):
    """Cut minimap, dial, and speed ladder and pack raw contiguous bytes."""
    mx0, mx1, my0, my1 = CROP_MINIMAP
    dx0, dx1, dy0, dy1 = CROP_DIAL
    sx0, sx1, sy0, sy1 = CROP_SPEED

    mp = np.ascontiguousarray(frame_1080p[my0:my1, mx0:mx1])
    dl = np.ascontiguousarray(frame_1080p[dy0:dy1, dx0:dx1])
    sp = np.ascontiguousarray(frame_1080p[sy0:sy1, sx0:sx1])
    return mp.tobytes() + dl.tobytes() + sp.tobytes()


def unpack_crops(buf):
    """Unpack raw bytes back into (minimap_343x343, dial_200x200, speed_110x150)."""
    if len(buf) != TOTAL_PAYLOAD_BYTES:
        return None
    n_mp = 343 * 343 * 3
    n_dl = 200 * 200 * 3
    mp = np.frombuffer(buf[:n_mp], dtype=np.uint8).reshape((343, 343, 3)).copy()
    dl = np.frombuffer(buf[n_mp : n_mp + n_dl], dtype=np.uint8).reshape((200, 200, 3)).copy()
    sp = np.frombuffer(buf[n_mp + n_dl :], dtype=np.uint8).reshape((150, 110, 3)).copy()
    return mp, dl, sp


class HudSender:
    """Plays a 1920x1080@60 video in real time without falling behind, optionally
    applies a paint hook and 4:2:0 capture-card color, cuts the 3 HUD regions,
    and transmits them in <= 1,400-byte UDP packets.
    """

    def __init__(
        self,
        video_path,
        dest_ip="127.0.0.1",
        dest_port=5005,
        fps=10,
        capture_card_420=False,
        paint_fn=None,
    ):
        if int(fps) not in (4, 10, 15):
            raise ValueError("fps must be 4, 10, or 15")
        self.video_path = str(video_path)
        self.dest = (str(dest_ip), int(dest_port))
        self.fps = int(fps)
        self.capture_card_420 = bool(capture_card_420)
        self.paint_fn = paint_fn
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.setblocking(False)

    def _service_echo(self):
        """Reply immediately to any clock-sync / RTT probe packet from the receiver."""
        while True:
            try:
                data, addr = self.sock.recvfrom(256)
            except (BlockingIOError, OSError):
                break
            if len(data) >= HDR_SIZE and data[:4] == MAGIC and data[4] == 2:
                reply = struct.pack(
                    HDR_FMT,
                    MAGIC,
                    3,  # ECHO_REP
                    0,
                    0,
                    1,
                    struct.unpack(HDR_FMT, data[:HDR_SIZE])[5],
                    0,
                )
                self.sock.sendto(reply, addr)

    def run(self, max_seconds=None):
        cap = cv2.VideoCapture(self.video_path)
        if not cap.isOpened():
            raise RuntimeError(f"Cannot open video: {self.video_path}")

        src_fps = cap.get(cv2.CAP_PROP_FPS) or 60.0
        step_s = 1.0 / float(self.fps)
        wall_start = time.perf_counter()
        next_due_s = 0.0
        cur_frame_idx = 0
        pic_id = 0

        try:
            while True:
                self._service_echo()
                elapsed_s = time.perf_counter() - wall_start
                if max_seconds is not None and elapsed_s >= max_seconds:
                    break

                if elapsed_s < next_due_s:
                    time.sleep(min(0.002, next_due_s - elapsed_s))
                    continue

                t_grab0 = time.perf_counter()
                # Advance directly to the video frame due right now; never fall behind
                target_frame_idx = int(round(elapsed_s * src_fps))
                while cur_frame_idx < target_frame_idx:
                    if not cap.grab():
                        return pic_id
                    cur_frame_idx += 1

                ret, frame = cap.read()
                if not ret:
                    break
                cur_frame_idx += 1

                if self.paint_fn is not None:
                    frame = self.paint_fn(frame, elapsed_s)

                if self.capture_card_420:
                    frame = apply_capture_card_420(frame)

                payload = pack_crops(frame)
                grab_us = int((time.perf_counter() - t_grab0) * 1_000_000)

                piece_count = math.ceil(len(payload) / MAX_CHUNK_BYTES)
                send_ts_ns = time.perf_counter_ns()
                pic_id += 1

                for piece_idx in range(piece_count):
                    off = piece_idx * MAX_CHUNK_BYTES
                    chunk = payload[off : off + MAX_CHUNK_BYTES]
                    pkt = (
                        struct.pack(
                            HDR_FMT,
                            MAGIC,
                            1,  # DATA
                            pic_id,
                            piece_idx,
                            piece_count,
                            send_ts_ns,
                            grab_us,
                        )
                        + chunk
                    )
                    self.sock.sendto(pkt, self.dest)

                # Snap schedule forward so slow frames never cause burst catch-up
                next_due_s += step_s
                if next_due_s < (time.perf_counter() - wall_start):
                    next_due_s = (time.perf_counter() - wall_start) + step_s
        finally:
            cap.release()
            self.sock.close()
        return pic_id


class HudReceiver:
    """Receives <=1400-byte HUD UDP datagrams, always returns the newest complete
    picture, drops/counts incomplete or out-of-order pictures, measures cross-PC
    RTT via echo probes, and reports per-stage delays in milliseconds.
    """

    def __init__(self, bind_ip="0.0.0.0", bind_port=5005, sender_addr=("127.0.0.1", 5005), fps=10):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4 * 1024 * 1024)
        self.sock.bind((str(bind_ip), int(bind_port)))
        self.sock.setblocking(False)
        self.sender_addr = sender_addr
        self.fps = int(fps)

        self.inflight = {}  # pic_id -> {'count': int, 'chunks': dict, 'send_ns': int, 'grab_us': int, 'first_rx_ns': int}
        self.last_delivered_id = 0
        self.last_delivery_ns = None
        self.dropped_incomplete = 0
        self.dropped_late = 0
        self.delivered_count = 0
        self.rtt_ms = None
        self.last_probe_ns = 0

    def _maybe_probe_rtt(self, now_ns):
        """Measure true two-PC network round-trip time every 1.0 s without clock sync."""
        if (now_ns - self.last_probe_ns) < 1_000_000_000:
            return
        self.last_probe_ns = now_ns
        probe = struct.pack(HDR_FMT, MAGIC, 2, 0, 0, 1, now_ns, 0)
        try:
            self.sock.sendto(probe, self.sender_addr)
        except OSError:
            pass

    def poll(self):
        """Drain socket and return newest complete frame + timing stats, or None."""
        now_ns = time.perf_counter_ns()
        self._maybe_probe_rtt(now_ns)

        while True:
            try:
                data, addr = self.sock.recvfrom(2048)
            except (BlockingIOError, OSError):
                break

            if len(data) < HDR_SIZE or data[:4] != MAGIC:
                continue

            _, msg_type, pic_id, piece_idx, piece_count, send_ts_ns, grab_us = struct.unpack(
                HDR_FMT, data[:HDR_SIZE]
            )
            rx_ns = time.perf_counter_ns()

            if msg_type == 3:  # ECHO_REP
                self.rtt_ms = (rx_ns - send_ts_ns) / 1e6
                continue

            if msg_type != 1:
                continue

            self.sender_addr = addr

            # Drop late packets belonging to an already-superseded picture
            if pic_id <= self.last_delivered_id:
                self.dropped_late += 1
                continue

            entry = self.inflight.get(pic_id)
            if entry is None:
                entry = {
                    "count": piece_count,
                    "chunks": {},
                    "send_ns": send_ts_ns,
                    "grab_us": grab_us,
                    "first_rx_ns": rx_ns,
                    "last_rx_ns": rx_ns,
                }
                self.inflight[pic_id] = entry

            entry["chunks"][piece_idx] = data[HDR_SIZE:]
            entry["last_rx_ns"] = rx_ns

        # Find the newest complete picture in inflight
        complete_ids = [
            pid for pid, ent in self.inflight.items() if len(ent["chunks"]) == ent["count"]
        ]
        if not complete_ids:
            return None

        newest_id = max(complete_ids)
        newest = self.inflight[newest_id]

        # Drop and count any older incomplete or superseded pictures
        for pid in list(self.inflight.keys()):
            if pid < newest_id:
                if len(self.inflight[pid]["chunks"]) < self.inflight[pid]["count"]:
                    self.dropped_incomplete += 1
                else:
                    self.dropped_late += 1
                del self.inflight[pid]
        del self.inflight[newest_id]

        raw_bytes = b"".join(newest["chunks"][i] for i in range(newest["count"]))
        crops = unpack_crops(raw_bytes)
        if crops is None:
            self.dropped_incomplete += 1
            return None

        t_unpack_ns = time.perf_counter_ns()
        self.last_delivered_id = newest_id
        self.delivered_count += 1

        # Stage delays (ms):
        # - grab_ms: sender crop + optional 4:2:0 time
        # - send_wire_ms: half-RTT on two PCs, or exact one-way clock diff on 127.0.0.1
        # - recv_reassemble_ms: first-packet arrival to unpacked NumPy arrays
        # - frame_cadence_wait_ms: expected average wait for next picture = 500 / fps ms
        grab_ms = newest["grab_us"] / 1000.0
        recv_reassemble_ms = (t_unpack_ns - newest["first_rx_ns"]) / 1e6
        if self.rtt_ms is not None:
            wire_ms = self.rtt_ms * 0.5
        else:
            wire_ms = max(0.0, (newest["first_rx_ns"] - newest["send_ns"]) / 1e6)

        avg_cadence_wait_ms = 500.0 / float(self.fps)
        self.last_delivery_ns = t_unpack_ns

        stats = {
            "pic_id": newest_id,
            "grab_ms": round(grab_ms, 2),
            "wire_ms": round(wire_ms, 2),
            "recv_ms": round(recv_reassemble_ms, 2),
            "avg_next_pic_wait_ms": round(avg_cadence_wait_ms, 2),
            "max_next_pic_wait_ms": round(1000.0 / float(self.fps), 2),
            "dropped_incomplete": self.dropped_incomplete,
            "dropped_late": self.dropped_late,
        }
        return crops, stats


def run_benchmark(video_path, fps=10, capture_card_420=True, seconds=10.0, crew_fn=None):
    """Self-test harness on 127.0.0.1 reporting per-stage delays including crew_ms."""
    import threading

    rx = HudReceiver(bind_ip="127.0.0.1", bind_port=5005, sender_addr=("127.0.0.1", 5006), fps=fps)
    tx = HudSender(
        video_path=video_path,
        dest_ip="127.0.0.1",
        dest_port=5005,
        fps=fps,
        capture_card_420=capture_card_420,
    )
    tx.sock.bind(("127.0.0.1", 5006))

    t_thread = threading.Thread(target=tx.run, kwargs={"max_seconds": seconds}, daemon=True)
    t_thread.start()

    records = []
    t_end = time.perf_counter() + seconds + 0.5
    while time.perf_counter() < t_end:
        res = rx.poll()
        if res is None:
            time.sleep(0.001)
            continue
        crops, st = res
        t_c0 = time.perf_counter()
        if crew_fn is not None:
            crew_fn(crops[0], crops[1], crops[2])
        st["crew_ms"] = round((time.perf_counter() - t_c0) * 1000.0, 2)
        records.append(st)

    t_thread.join(timeout=1.0)
    rx.sock.close()
    return records


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="HUD 1080p60 UDP sender/receiver benchmark")
    ap.add_argument("video", help="1920x1080 60fps video path")
    ap.add_argument("--fps", type=int, default=10, choices=[4, 10, 15])
    ap.add_argument("--card420", action="store_true", help="Apply 4:2:0 capture-card color before cropping")
    ap.add_argument("--seconds", type=float, default=10.0)
    args = ap.parse_args()

    recs = run_benchmark(args.video, fps=args.fps, capture_card_420=args.card420, seconds=args.seconds)
    if recs:
        for key in ("grab_ms", "wire_ms", "recv_ms", "crew_ms", "avg_next_pic_wait_ms"):
            vals = [r[key] for r in recs]
            print(f"{key:22s}: median={np.median(vals):.2f} ms, worst={np.max(vals):.2f} ms")
        print(f"delivered={len(recs)}, dropped_incomplete={recs[-1]['dropped_incomplete']}, dropped_late={recs[-1]['dropped_late']}")

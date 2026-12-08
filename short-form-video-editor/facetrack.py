"""Face tracking for the 9:16 crop.

Finds the speaker's face a few times a second, then moves a virtual camera
like a calm operator would: it holds still while you stay near the centre,
glides over when you move, and never jumps. The path is handed to ffmpeg's
crop filter with sendcmd, so the crop follows you frame by frame.
"""
import subprocess
from pathlib import Path

import numpy as np

DETECT_FPS = 5      # face checks per second
DETECT_W = 480      # frames are shrunk to this width for detection (fast)
OUT_W, OUT_H, OUT_FPS = 1080, 1920, 30


def probe_size(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
         "stream=width,height:stream_side_data=rotation", "-of", "default=nw=1", str(path)],
        capture_output=True, text=True).stdout
    vals = dict(l.split("=", 1) for l in out.splitlines() if "=" in l)
    w, h = int(vals["width"]), int(vals["height"])
    if vals.get("rotation", "0").lstrip("-") in ("90", "270"):
        w, h = h, w  # phone clips: ffmpeg auto-rotates, so swap
    return w, h


def frames(path, fps, width):
    """Yield (time, grayscale frame) using ffmpeg, so any phone codec/rotation works."""
    w, h = probe_size(path)
    height = int(round(h * width / w / 2)) * 2
    proc = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-i", str(path), "-vf", f"fps={fps},scale={width}:{height}",
         "-f", "rawvideo", "-pix_fmt", "gray", "-"], stdout=subprocess.PIPE)
    size, i = width * height, 0
    while True:
        buf = proc.stdout.read(size)
        if len(buf) < size:
            break
        yield i / fps, np.frombuffer(buf, np.uint8).reshape(height, width)
        i += 1
    proc.wait()


def detect_faces(path):
    """Return [(time, face_centre_x as 0..1 of frame width)], biggest face per frame.
    Times with no face are left out."""
    import cv2  # opencv-python-headless; its face model ships with it
    cascade = cv2.CascadeClassifier(str(Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"))
    profile = cv2.CascadeClassifier(str(Path(cv2.data.haarcascades) / "haarcascade_profileface.xml"))
    found = []
    for t, img in frames(path, DETECT_FPS, DETECT_W):
        img = cv2.equalizeHist(img)
        min_side = img.shape[0] // 10
        faces = cascade.detectMultiScale(img, 1.1, 5, minSize=(min_side, min_side))
        if len(faces) == 0:  # turned head
            faces = profile.detectMultiScale(img, 1.1, 5, minSize=(min_side, min_side))
        if len(faces):
            x, y, w, h = max(faces, key=lambda f: f[2] * f[3])
            found.append((t, (x + w / 2) / img.shape[1]))
    return found


def camera_path(detections, duration, src_w_scaled, deadzone=0.12, ease=0.12):
    """Per-output-frame crop x (in pixels of the frame scaled to 1920 high).

    detections: [(t, centre 0..1)]
    deadzone:   how far (share of crop width) you can move off-centre before the camera follows
    ease:       share of the remaining distance covered each frame (lower = smoother)
    """
    max_x = src_w_scaled - OUT_W
    n = max(1, int(round(duration * OUT_FPS)))
    if not detections or max_x <= 0:
        return [max(0, max_x // 2)] * n
    ts = np.array([d[0] for d in detections])
    cx = np.array([d[1] for d in detections]) * src_w_scaled
    # drop one-off false detections: median of each detection and its neighbours
    if len(cx) >= 3:
        cx = np.array([np.median(cx[max(0, i - 1):i + 2]) for i in range(len(cx))])
    target = np.interp(np.arange(n) / OUT_FPS, ts, cx)  # holds first/last value at the ends

    xs, cam, vel, moving = [], float(target[0]), 0.0, False
    dz = deadzone * OUT_W
    settle = 0.02 * OUT_W
    for goal in target:
        off = goal - cam
        if abs(off) > dz:          # you left the comfy middle: start following
            moving = True
        elif abs(off) < settle:    # you are centred again: hold still
            moving = False
        want = off * ease if moving else 0.0
        vel = vel * 0.7 + want * 0.3   # ease in and out, no sudden starts
        cam += vel
        xs.append(int(round(min(max(cam - OUT_W / 2, 0), max_x))))
    return xs


def write_sendcmd(xs, path):
    """One crop position per frame. Only writes when the position changes."""
    lines, last = [], None
    for i, x in enumerate(xs):
        if x != last:
            lines.append(f"{i / OUT_FPS:.4f} crop@track x {x};")
            last = x
    Path(path).write_text("\n".join(lines) + "\n")


def tracked_filter(clip, cmd_file, duration, detections=None):
    """ffmpeg -vf chain that scales to 1920 high and crops 1080 wide around the face.
    Returns (filter, message). Falls back to a centre crop if tracking is not possible."""
    w, h = probe_size(clip)
    centre = f"scale={OUT_W}:{OUT_H}:force_original_aspect_ratio=increase,crop={OUT_W}:{OUT_H}"
    scaled_w = int(round(w * OUT_H / h / 2)) * 2
    if scaled_w <= OUT_W + 8:
        return centre, "already vertical, no tracking needed"
    if detections is None:
        try:
            detections = detect_faces(clip)
        except ImportError:
            return centre, "OpenCV not installed, centre crop (run setup.sh)"
    if not detections:
        return centre, "no face found, centre crop"
    xs = camera_path(detections, duration, scaled_w)
    write_sendcmd(xs, cmd_file)
    cmd = str(cmd_file).replace("\\", "/").replace(":", "\\:").replace("'", "\\'")
    start = xs[0]
    return (f"scale={scaled_w}:{OUT_H},sendcmd=f='{cmd}',crop@track={OUT_W}:{OUT_H}:{start}:0",
            f"tracking face ({len(detections)} detections)")

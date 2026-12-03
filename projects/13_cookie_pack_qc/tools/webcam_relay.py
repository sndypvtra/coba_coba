#!/usr/bin/env python3
"""Shares a webcam of this computer as an MJPEG stream, for the container to read.

Docker Desktop on Mac and Windows cannot hand a USB/laptop camera to a container. Run this on the computer
(outside Docker), then set the source to  http://host.docker.internal:8081/video.mjpg

    pip install opencv-python
    python tools/webcam_relay.py --camera 0 --port 8081 [--width 1280 --height 720]

(Simpler alternative with no install: source "browser" and the button "Pakai kamera browser" in the dashboard.)
"""

from __future__ import annotations

import argparse
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import cv2

latest = {"jpg": None, "seq": 0}
lock = threading.Lock()


def grab(cam: int, w: int, h: int, fps: float):
    cap = cv2.VideoCapture(cam)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, w)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, h)
    if not cap.isOpened():
        raise SystemExit(f"camera {cam} tidak bisa dibuka")
    print(f"camera {cam}: {int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))}x{int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))}")
    while True:
        ok, frame = cap.read()
        if not ok:
            time.sleep(0.05)
            continue
        jpg = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 85])[1].tobytes()
        with lock:
            latest["jpg"], latest["seq"] = jpg, latest["seq"] + 1
        time.sleep(max(0.0, 1.0 / fps - 0.005))


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/snapshot.jpg"):
            with lock:
                jpg = latest["jpg"]
            if jpg is None:
                self.send_error(503)
                return
            self.send_response(200)
            self.send_header("Content-Type", "image/jpeg")
            self.end_headers()
            self.wfile.write(jpg)
            return
        if not self.path.startswith("/video"):
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
        self.end_headers()
        last = -1
        try:
            while True:
                with lock:
                    jpg, seq = latest["jpg"], latest["seq"]
                if jpg is not None and seq != last:
                    last = seq
                    self.wfile.write(b"--frame\r\nContent-Type: image/jpeg\r\nContent-Length: " + str(len(jpg)).encode() + b"\r\n\r\n" + jpg + b"\r\n")
                time.sleep(0.01)
        except (BrokenPipeError, ConnectionResetError):
            return

    def log_message(self, *a):
        pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--camera", type=int, default=0)
    ap.add_argument("--port", type=int, default=8081)
    ap.add_argument("--width", type=int, default=1280)
    ap.add_argument("--height", type=int, default=720)
    ap.add_argument("--fps", type=float, default=20)
    a = ap.parse_args()
    threading.Thread(target=grab, args=(a.camera, a.width, a.height, a.fps), daemon=True).start()
    print(f"stream: http://localhost:{a.port}/video.mjpg  (container: http://host.docker.internal:{a.port}/video.mjpg)")
    ThreadingHTTPServer(("0.0.0.0", a.port), Handler).serve_forever()


if __name__ == "__main__":
    main()

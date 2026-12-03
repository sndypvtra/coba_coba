"""Picture sources. Every source keeps only the newest frame: the analysis always works on the present,
never on a backlog.

- "0", "1", ...           a USB camera (Linux: pass the device to the container, see docker-compose.yml)
- "rtsp://..."/"http://..."  an IP camera, a phone app (IP Webcam, DroidCam) or tools/webcam_relay.py
- "file:/path/video.mp4"  a recording, played at its own speed and looped (demo, tests)
- "browser"               the dashboard page sends the camera of the computer or phone it runs on
"""

from __future__ import annotations

import threading
import time

import cv2
import numpy as np


class Source:
    kind = "none"

    def __init__(self):
        self._frame: np.ndarray | None = None
        self._t = 0.0
        self._seq = 0
        self._lock = threading.Lock()
        self.error: str | None = None
        self.label = ""

    def _put(self, frame: np.ndarray, t: float | None = None):
        with self._lock:
            self._frame, self._t, self._seq = frame, time.time() if t is None else t, self._seq + 1

    def latest(self) -> tuple[np.ndarray | None, float, int]:
        with self._lock:
            return self._frame, self._t, self._seq

    def start(self):
        pass

    def stop(self):
        pass


class CaptureSource(Source):
    """OpenCV capture in its own thread; reconnects when the stream drops."""

    def __init__(self, spec: str, width: int = 1280, height: int = 720, loop: bool = True):
        super().__init__()
        self.spec = spec
        self.is_file = spec.startswith("file:")
        self.kind = "file" if self.is_file else ("usb" if spec.isdigit() else "stream")
        self.label = {"file": "Rekaman", "usb": f"USB CAM {spec}", "stream": "IP CAM"}[self.kind]
        self.width, self.height, self.loop = width, height, loop
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self.file_pos = 0.0

    def _open(self):
        if self.is_file:
            return cv2.VideoCapture(self.spec[5:])
        if self.kind == "usb":
            cap = cv2.VideoCapture(int(self.spec))
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
            return cap
        cap = cv2.VideoCapture(self.spec, cv2.CAP_FFMPEG)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        return cap

    def start(self):
        self._thread = threading.Thread(target=self._run, name="camera", daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=3)

    def _run(self):
        backoff = 1.0
        while not self._stop.is_set():
            cap = self._open()
            if not cap.isOpened():
                self.error = f"Kamera/stream tidak bisa dibuka: {self.spec}"
                self._stop.wait(backoff)
                backoff = min(10.0, backoff * 2)
                continue
            self.error, backoff = None, 1.0
            fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
            period = 1.0 / fps if self.is_file and 1 <= fps <= 120 else 0.0
            t0, n = time.time(), 0
            while not self._stop.is_set():
                ok, frame = cap.read()
                if not ok:
                    break
                if self.is_file:                                   # play the recording at its own speed
                    n += 1
                    self.file_pos = n * period
                    wait = t0 + n * period - time.time()
                    if wait > 0:
                        time.sleep(wait)
                self._put(frame)
            cap.release()
            if self.is_file and not self.loop:
                self.error = "Rekaman selesai"
                return
            if not self.is_file:
                self.error = "Stream terputus, menyambung ulang…"
                self._stop.wait(1.0)


class PushSource(Source):
    """Frames sent by the dashboard page (the browser's camera) as JPEG over a WebSocket."""
    kind = "browser"

    def __init__(self):
        super().__init__()
        self.label = "Kamera browser"
        self.error = "Menunggu kamera browser: buka dashboard, klik 'Pakai kamera browser'"

    def push_jpeg(self, data: bytes) -> bool:
        frame = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
        if frame is None:
            return False
        self.error = None
        self._put(frame)
        return True


def make_source(spec: str, width: int, height: int, loop: bool) -> Source:
    spec = spec.strip()
    if spec == "browser":
        return PushSource()
    return CaptureSource(spec, width, height, loop)

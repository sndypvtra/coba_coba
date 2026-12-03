"""The worker: newest frame -> detector -> QC engine -> overlay -> JPEG for the stream, state for the dashboard,
events with snapshots into the store. One thread; the web side only reads what it leaves behind."""

from __future__ import annotations

import logging
import statistics
import threading
import time

import cv2
import numpy as np

from .camera import PushSource, Source, make_source
from .config import SettingsStore
from .detector import Detector
from .engine import Engine
from .render import draw
from .slots import fill_ratio, slot_cells
from .store import Store

log = logging.getLogger("qc")

ROTATE = {90: cv2.ROTATE_90_CLOCKWISE, 180: cv2.ROTATE_180, 270: cv2.ROTATE_90_COUNTERCLOCKWISE}


def placeholder(text: str, w: int = 960, h: int = 540) -> np.ndarray:
    img = np.full((h, w, 3), (19, 14, 10), np.uint8)
    for k, line in enumerate(text.split("\n")):
        cv2.putText(img, line, (40, h // 2 - 20 + 34 * k), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (184, 169, 155), 2, cv2.LINE_AA)
    return img


class Pipeline:
    def __init__(self, settings: SettingsStore, store: Store, detector: Detector | None = None):
        self.settings = settings
        self.store = store
        s = settings.s
        self.detector = detector or Detector(s.model_path, s.det_conf, s.det_iou)
        self.engine = Engine(settings, next_box_id=store.next_box_id())
        self.engine.counters.update(store.stats())                       # counts survive a restart
        self.history = store.boxes(12)
        self.source: Source = make_source(s.source, s.camera_width, s.camera_height, s.loop_file)
        self.jpeg: bytes = self._encode(placeholder("Menyiapkan kamera..."))
        self.jpeg_seq = 0
        self.state: dict = self.engine.state()
        self.state_seq = 0
        self.fps = 0.0
        self.infer_ms = 0.0
        self.last_frame: np.ndarray | None = None
        self._stop = threading.Event()
        self._lock = threading.RLock()
        self._thread: threading.Thread | None = None
        self._cal: dict | None = None
        self.new_events: list[dict] = []

    # ------------------------------------------------------------------ control
    def start(self):
        self.source.start()
        self._thread = threading.Thread(target=self._run, name="pipeline", daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()
        self.source.stop()
        if self._thread:
            self._thread.join(timeout=3)

    def set_source(self, spec: str):
        s = self.settings.s
        old = self.source
        self.source = make_source(spec, s.camera_width, s.camera_height, s.loop_file)
        old.stop()
        self.source.start()

    def push_frame(self, data: bytes) -> bool:
        src = self.source
        return isinstance(src, PushSource) and src.push_jpeg(data)

    def start_calibration(self, kind: str, seconds: float = 2.0):
        if kind not in ("full", "empty"):
            raise ValueError("kind: full / empty")
        with self._lock:
            self._cal = {"kind": kind, "until": time.time() + seconds, "samples": [], "status": "berjalan"}

    def calibration_status(self) -> dict:
        with self._lock:
            c = self._cal
            return {"kind": c["kind"], "status": c["status"], "samples": len(c["samples"])} if c else {"status": "idle"}

    def finish_box(self):
        with self._lock:
            evs = self.engine.finish_box()
            self._store_events(evs, self.last_frame)

    # ------------------------------------------------------------------ loop
    def _encode(self, img) -> bytes:
        return cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 80])[1].tobytes()

    def _run(self):
        last_seq, times = -1, []
        while not self._stop.is_set():
            s = self.settings.s
            frame, t_frame, seq = self.source.latest()
            if frame is None or seq == last_seq:
                if frame is None and self.source.error:
                    self.jpeg = self._encode(placeholder(self.source.error.replace(": ", ":\n", 1)))
                    self.jpeg_seq += 1
                    with self._lock:
                        self.state = self._compose(time.time())
                        self.state_seq += 1
                time.sleep(0.02)
                continue
            last_seq = seq
            t0 = time.time()
            try:
                self._step(frame, t0)
            except Exception:                                            # one bad frame never stops the station
                log.exception("frame failed")
            times.append(time.time())
            times = [x for x in times if times[-1] - x < 2.0]
            self.fps = (len(times) - 1) / (times[-1] - times[0]) if len(times) > 1 else 0.0
            wait = 1.0 / max(1.0, s.max_fps) - (time.time() - t0)
            if wait > 0:
                time.sleep(wait)

    def _step(self, frame: np.ndarray, t: float):
        s = self.settings.s
        if s.rotate in ROTATE:
            frame = cv2.rotate(frame, ROTATE[s.rotate])
        h, w = frame.shape[:2]
        if w > s.process_width:
            frame = cv2.resize(frame, (s.process_width, int(h * s.process_width / w)), interpolation=cv2.INTER_AREA)
        ti = time.time()
        dets = self.detector.detect(frame)
        self.infer_ms = 0.8 * self.infer_ms + 0.2 * (time.time() - ti) * 1000 if self.infer_ms else (time.time() - ti) * 1000
        with self._lock:
            events = self.engine.update(frame, dets, t)
            st = self.engine.state(t)
            self._calibrate(frame, t)
            out = draw(frame, st, self.engine.hand_boxes, self.engine.track, s.slots)
            self.last_frame = out
            self._store_events(events, out)
            self.state = self._compose(t, st)
            self.state_seq += 1
        self.jpeg = self._encode(out)
        self.jpeg_seq += 1

    def _store_events(self, events, frame):
        for ev in events:
            snap = frame if ev.kind != "box_in" else None
            self.store.add_event(ev, snap)
            self.new_events.append(ev.as_dict())
            if ev.kind in ("box_out", "box_short") and self.engine.history:
                self.store.add_box(self.engine.history[0])
                self.history = self.store.boxes(12)
        del self.new_events[:-50]

    def _calibrate(self, frame, t):
        c = self._cal
        if not c or c["status"] != "berjalan":
            return
        e = self.engine
        if e.track and e.track[0] == "box_open" and not e.hand_boxes:
            c["samples"].append([fill_ratio(frame, cell) for cell in slot_cells(e.track[1], self.settings.s.slots)])
        if t >= c["until"]:
            if len(c["samples"]) < 5:
                c["status"] = "gagal: box terbuka tidak terlihat tanpa tangan"
                return
            med = [statistics.median(col) for col in zip(*c["samples"])]
            cal = dict(self.settings.calibration)
            cal[c["kind"]] = [round(v, 3) for v in med]
            cal[c["kind"] + "_at"] = time.time()
            self.settings.save_calibration(cal)
            c["status"] = "selesai"

    def _compose(self, t, st: dict | None = None) -> dict:
        st = dict(st or self.engine.state(t))
        st["history"] = self.history
        st.update({"fps": round(self.fps, 1), "infer_ms": round(self.infer_ms, 1), "source": self.source.label,
                   "source_kind": self.source.kind, "source_error": self.source.error,
                   "thresholds": [round(v, 3) for v in self.settings.thresholds()],
                   "calibration": {k: v for k, v in self.settings.calibration.items() if not k.endswith("_at")},
                   "cal_status": self.calibration_status() if self._cal else {"status": "idle"},
                   "product": self.settings.s.product, "beep": self.settings.s.beep})
        return st

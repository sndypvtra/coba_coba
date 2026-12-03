"""Settings: environment variables at start, then whatever the operator changes in the dashboard
(kept in <data>/settings.json so a restart of the container keeps the calibration)."""

from __future__ import annotations

import json
import os
import threading
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _env(name: str, default):
    v = os.environ.get(name)
    if v is None:
        return default
    if isinstance(default, bool):
        return v.strip().lower() in ("1", "true", "yes", "on")
    if isinstance(default, int):
        return int(v)
    if isinstance(default, float):
        return float(v)
    return v


@dataclass
class Settings:
    # where the pictures come from: "0" (USB camera 0), "rtsp://..." / "http://..." (IP camera, phone app),
    # "file:/path/video.mp4" (a recording, looped), "browser" (the dashboard sends the browser's camera)
    source: str = "browser"
    loop_file: bool = True
    camera_width: int = 1280
    camera_height: int = 720
    rotate: int = 0                       # 0/90/180/270: turn the picture before anything else
    max_fps: float = 15.0                 # frames analysed per second at most

    # product
    product: str = "Butter cookie · 3 pcs"
    slots: int = 3

    # detector
    model_path: str = str(ROOT / "models" / "cookie_box_yolo11n.onnx")
    det_conf: float = 0.35
    det_iou: float = 0.5
    process_width: int = 960              # the frame is reduced to this width before analysis

    # slot reading: share of "pack" pixels (red wrapper or cookie) in the middle of a slot
    fill_threshold: float = 0.45
    hysteresis: float = 0.06
    slot_confirm_s: float = 0.4           # a slot must read the same this long before its state changes
    hand_overlap: float = 0.12            # a hand box covering this share of a slot hides the slot

    # alerting
    settle_s: float = 1.0                 # no hand over the box for this long before the box is judged
    alert_after_s: float = 1.2            # an incomplete reading must last this long to raise the alert
    box_gone_s: float = 1.5               # no box for this long: the box has left the station
    beep: bool = True

    data_dir: str = "/data"

    def public(self) -> dict:
        d = asdict(self)
        d.pop("data_dir", None)
        return d


_EDITABLE = {"source", "loop_file", "rotate", "max_fps", "product", "slots", "det_conf", "fill_threshold", "hysteresis",
             "slot_confirm_s", "hand_overlap", "settle_s", "alert_after_s", "box_gone_s", "beep", "camera_width",
             "camera_height"}


class SettingsStore:
    def __init__(self, data_dir: str | None = None):
        s = Settings()
        for f in fields(Settings):
            setattr(s, f.name, _env("QC_" + f.name.upper(), getattr(s, f.name)))
        if data_dir:
            s.data_dir = data_dir
        Path(s.data_dir).mkdir(parents=True, exist_ok=True)
        self._path = Path(s.data_dir) / "settings.json"
        self._lock = threading.Lock()
        if self._path.exists():
            try:
                saved = json.loads(self._path.read_text())
                for k, v in saved.items():
                    if k in _EDITABLE:
                        setattr(s, k, type(getattr(s, k))(v))
            except (ValueError, TypeError):
                pass
        self.s = s
        self.calibration: dict = self._load_cal()

    def update(self, changes: dict) -> dict:
        bad = [k for k in changes if k not in _EDITABLE]
        if bad:
            raise ValueError(f"tidak bisa diubah: {', '.join(bad)}")
        with self._lock:
            for k, v in changes.items():
                setattr(self.s, k, type(getattr(self.s, k))(v))
            if not 1 <= self.s.slots <= 12:
                raise ValueError("jumlah slot 1–12")
            self._path.write_text(json.dumps({k: getattr(self.s, k) for k in _EDITABLE}, indent=1))
        return self.s.public()

    # calibration: per-slot fill readings of a full and an empty box, taken with the operator's own camera
    def _load_cal(self) -> dict:
        p = Path(self.s.data_dir) / "calibration.json"
        if p.exists():
            try:
                return json.loads(p.read_text())
            except ValueError:
                return {}
        return {}

    def save_calibration(self, cal: dict) -> None:
        self.calibration = cal
        (Path(self.s.data_dir) / "calibration.json").write_text(json.dumps(cal, indent=1))

    def thresholds(self) -> list[float]:
        """Per-slot thresholds: midway between the calibrated full and empty readings, else the default."""
        n = self.s.slots
        full, empty = self.calibration.get("full"), self.calibration.get("empty")
        out = []
        for k in range(n):
            f = full[k] if full and len(full) == n else None
            e = empty[k] if empty and len(empty) == n else None
            if f is not None and e is not None and f - e > 0.15:
                out.append((f + e) / 2)
            elif f is not None:
                out.append(min(self.s.fill_threshold, 0.6 * f))
            else:
                out.append(self.s.fill_threshold)
        return out

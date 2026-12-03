"""The box and hand detector: a YOLO11n trained on the cookie box, exported to ONNX and run with ONNX Runtime
on the CPU (no PyTorch in the container)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

CLASSES = ["box_open", "box_closed", "hand"]


@dataclass
class Det:
    cls: str
    conf: float
    box: tuple[float, float, float, float]      # x1, y1, x2, y2 in the frame given to detect()

    def as_dict(self) -> dict:
        return {"cls": self.cls, "conf": round(self.conf, 3), "box": [round(v, 1) for v in self.box]}


def letterbox(img: np.ndarray, size: int) -> tuple[np.ndarray, float, int, int]:
    h, w = img.shape[:2]
    r = min(size / h, size / w)
    nw, nh = int(round(w * r)), int(round(h * r))
    out = np.full((size, size, 3), 114, np.uint8)
    px, py = (size - nw) // 2, (size - nh) // 2
    out[py:py + nh, px:px + nw] = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_LINEAR)
    return out, r, px, py


class Detector:
    def __init__(self, model_path: str, conf: float = 0.35, iou: float = 0.5, threads: int = 0):
        import onnxruntime as ort
        p = Path(model_path)
        if not p.exists():
            raise FileNotFoundError(f"model tidak ditemukan: {p}")
        so = ort.SessionOptions()
        if threads:
            so.intra_op_num_threads = threads
        so.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        self.sess = ort.InferenceSession(str(p), so, providers=["CPUExecutionProvider"])
        inp = self.sess.get_inputs()[0]
        self.input_name = inp.name
        self.size = int(inp.shape[2]) if isinstance(inp.shape[2], int) else 480
        meta = p.with_suffix(".json")
        self.classes = json.loads(meta.read_text()).get("classes", CLASSES) if meta.exists() else CLASSES
        self.conf, self.iou = conf, iou

    def detect(self, img_bgr: np.ndarray) -> list[Det]:
        lb, r, px, py = letterbox(img_bgr, self.size)
        x = cv2.cvtColor(lb, cv2.COLOR_BGR2RGB).transpose(2, 0, 1)[None].astype(np.float32) / 255.0
        out = self.sess.run(None, {self.input_name: x})[0][0]          # (4 + nc, N)
        out = out.T
        scores = out[:, 4:]
        cls = scores.argmax(1)
        conf = scores[np.arange(len(scores)), cls]
        keep = conf >= self.conf
        if not keep.any():
            return []
        b, cls, conf = out[keep, :4], cls[keep], conf[keep]
        x1 = (b[:, 0] - b[:, 2] / 2 - px) / r
        y1 = (b[:, 1] - b[:, 3] / 2 - py) / r
        w, h = b[:, 2] / r, b[:, 3] / r
        H, W = img_bgr.shape[:2]
        dets: list[Det] = []
        for c in np.unique(cls):                                        # non-maximum suppression per class
            idx = np.where(cls == c)[0]
            rects = [[float(x1[i]), float(y1[i]), float(w[i]), float(h[i])] for i in idx]
            kept = cv2.dnn.NMSBoxes(rects, [float(conf[i]) for i in idx], self.conf, self.iou)
            for k in np.array(kept).reshape(-1):
                i = idx[int(k)]
                bx = (max(0.0, float(x1[i])), max(0.0, float(y1[i])), min(W, float(x1[i] + w[i])), min(H, float(y1[i] + h[i])))
                dets.append(Det(self.classes[int(c)], float(conf[i]), bx))
        return sorted(dets, key=lambda d: -d.conf)

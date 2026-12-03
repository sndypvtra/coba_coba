#!/usr/bin/env python3
"""Trains the box/hand detector and exports it for the service.

    pip install ultralytics onnx onnxruntime        # training only; the service itself needs neither
    ffmpeg -i your_video.mp4 -vf "fps=10,scale=540:-1" -q:v 3 frames/f_%04d.jpg
    python training/make_dataset.py frames training/labels.json dataset
    python training/train.py dataset/data.yaml --epochs 45
    # -> models/cookie_box_yolo11n.onnx (+ .json)

labels.json: per frame number, "tray" (open box body, without the lid) or "closed" (closed box) as
[x1, y1, x2, y2] in the 540-wide frames, "hands" as a list of boxes, and "slots" (1 pack, 0 empty, h hidden:
used only to score the system, not for training).
"""
import argparse
import json
import shutil
from pathlib import Path

from ultralytics import YOLO

ROOT = Path(__file__).resolve().parent.parent

ap = argparse.ArgumentParser()
ap.add_argument("data")
ap.add_argument("--epochs", type=int, default=45)
ap.add_argument("--imgsz", type=int, default=480)
ap.add_argument("--device", default="cpu")
a = ap.parse_args()

model = YOLO("yolo11n.pt")
model.train(data=a.data, epochs=a.epochs, imgsz=a.imgsz, batch=16, workers=2, device=a.device, project="runs", name="cookie",
            exist_ok=True, patience=30, hsv_h=0.015, hsv_s=0.5, hsv_v=0.4, degrees=8, translate=0.15, scale=0.5, fliplr=0.5,
            flipud=0.2, mosaic=1.0, close_mosaic=10, seed=7)
best = YOLO("runs/cookie/weights/best.pt")
onnx = best.export(format="onnx", imgsz=a.imgsz, opset=17, simplify=True, dynamic=False)
out = ROOT / "models" / "cookie_box_yolo11n.onnx"
shutil.copy(onnx, out)
out.with_suffix(".json").write_text(json.dumps({"classes": ["box_open", "box_closed", "hand"], "imgsz": a.imgsz}))
print("model:", out)

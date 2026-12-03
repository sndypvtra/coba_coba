#!/usr/bin/env python3
"""Runs the station logic on a recording, frame by frame on the recording's own clock (deterministic, as fast
as the CPU allows), and writes what happened: events, the per-frame reading, an annotated video, and, given
the hand-made keyframe labels, a score.

    python tools/run_video.py sample.mov --out out/ [--labels training/labels.json] [--video]
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
import time
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.config import SettingsStore          # noqa: E402
from app.detector import Detector             # noqa: E402
from app.engine import Engine, _iou           # noqa: E402
from app.render import draw                   # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--out", default="out")
    ap.add_argument("--labels", default=str(ROOT / "training" / "labels.json"))
    ap.add_argument("--model", default=None)
    ap.add_argument("--video-out", action="store_true", help="write the annotated video")
    ap.add_argument("--label-fps", type=float, default=10.0, help="frame rate the label frame numbers refer to")
    ap.add_argument("--label-width", type=float, default=540.0, help="frame width the label coordinates refer to")
    a = ap.parse_args(argv)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)

    st = SettingsStore(tempfile.mkdtemp(prefix="qc_run_"))
    if a.model:
        st.s.model_path = a.model
    det = Detector(st.s.model_path, st.s.det_conf, st.s.det_iou)
    eng = Engine(st, clock=lambda: 0.0)
    cap = cv2.VideoCapture(a.video)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    writer = None
    frames, events = [], []
    labels = json.load(open(a.labels))["frames"] if a.labels and Path(a.labels).exists() else {}
    k, t_run = 0, time.time()
    infer = []
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        t = k / fps
        h, w = frame.shape[:2]
        if w > st.s.process_width:
            frame = cv2.resize(frame, (st.s.process_width, int(h * st.s.process_width / w)), interpolation=cv2.INTER_AREA)
        ti = time.time()
        dets = det.detect(frame)
        infer.append((time.time() - ti) * 1000)
        evs = eng.update(frame, dets, t)
        s = eng.state(t)
        for e in evs:
            events.append(e.as_dict())
        frames.append({"t": round(t, 3), "verdict": s["verdict"], "count": s["count"], "alert": s["alert"],
                       "slots": [sl["state"] if not sl["hidden"] else "hidden" for sl in s["slots"]],
                       "ratios": [sl["ratio"] for sl in s["slots"]],
                       "box": s["box"]["xyxy"] if s["box"] else None, "box_cls": eng.track[0] if eng.track else None,
                       "dets": [d.as_dict() for d in dets]})
        if a.video_out:
            img = draw(frame, s, eng.hand_boxes, eng.track, st.s.slots, f"t {t:5.2f}s")
            if writer is None:
                writer = cv2.VideoWriter(str(out / "annotated.mp4"), cv2.VideoWriter_fourcc(*"mp4v"), fps, (img.shape[1], img.shape[0]))
            writer.write(img)
        k += 1
    if writer:
        writer.release()
    end_t = k / fps
    events += [e.as_dict() for e in eng._end_box(end_t, "rekaman selesai")] if eng.box else []
    (out / "events.json").write_text(json.dumps(events, indent=1, ensure_ascii=False))
    (out / "frames.json").write_text(json.dumps(frames))
    score = {"frames": k, "fps_video": fps, "seconds": round(end_t, 2), "infer_ms_median": round(sorted(infer)[len(infer) // 2], 1),
             "wall_s": round(time.time() - t_run, 1)}
    if labels and frames:
        score.update(evaluate(frames, labels, fps, a.label_fps, st.s.process_width / a.label_width))
    (out / "score.json").write_text(json.dumps(score, indent=1))
    print(json.dumps(score, indent=1))
    for e in events:
        print(f"{e['t']:6.2f}s  {e['severity']:6s}  {e['title']}  ·  {e['detail']}")


def evaluate(frames, labels, fps, label_fps, scale):
    """At every labelled keyframe: is the box found (IoU), and does each visible slot read right?
    A slot labelled 'h' (hidden by a hand) is not scored; the system may say anything there except a wrong
    confident state, which is counted separately."""
    box_hits = box_total = 0
    closed_hits = closed_total = 0
    slot_ok = slot_total = slot_hidden = 0
    wrong = []
    for key, lab in labels.items():
        i = int(round((int(key) - 1) / label_fps * fps))
        if i >= len(frames):
            continue
        f = frames[i]
        if "tray" in lab or "closed" in lab:
            gt = [v * scale for v in (lab.get("tray") or lab.get("closed"))]
            want = "box_open" if "tray" in lab else "box_closed"
            box_total += 1
            got = [d for d in f["dets"] if d["cls"] == want]
            if got and max(_iou(d["box"], gt) for d in got) >= 0.5:
                box_hits += 1
            if want == "box_closed":
                closed_total += 1
                closed_hits += int(f["box_cls"] == "box_closed")
        if "slots" in lab:
            for s_true, s_sys in zip(lab["slots"], f["slots"]):
                if s_true == "h":
                    continue
                slot_total += 1
                want = "filled" if s_true == "1" else "empty"
                if s_sys == want:
                    slot_ok += 1
                elif s_sys in ("hidden", "unknown"):
                    slot_hidden += 1
                else:
                    wrong.append({"frame": key, "t": f["t"], "label": lab["slots"], "system": f["slots"]})
    return {"box_found_iou50": f"{box_hits}/{box_total}", "closed_box_state": f"{closed_hits}/{closed_total}",
            "visible_slots_right": f"{slot_ok}/{slot_total}", "visible_slots_withheld": slot_hidden,
            "visible_slots_wrong": len(wrong), "slot_mistakes": wrong[:20]}


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""The demo video: a recording run through the station logic frame by frame, drawn as the dashboard
(1920 x 1080): the camera with what the system sees, the box count, the slot map, the alert, the event log
with snapshots, the box history, the count over time and the event timeline. Everything on screen comes from
the detector and the engine; nothing is scripted.

    python tools/render_demo.py sample.mov --out demo.mp4
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.config import SettingsStore          # noqa: E402
from app.detector import Detector             # noqa: E402
from app.engine import Engine                 # noqa: E402
from app.render import draw                   # noqa: E402

W, H = 1920, 1080
BG, S1, S2, BD = (10, 14, 19), (17, 24, 32), (24, 33, 44), (35, 47, 61)
T1, T2, T3 = (233, 238, 244), (155, 169, 184), (101, 116, 133)
BLUE, GREEN, RED, AMBER, CYAN, SLATE = (59, 130, 246), (34, 197, 94), (239, 68, 68), (245, 158, 11), (34, 211, 238), (148, 163, 184)
SEV = {"high": RED, "medium": AMBER, "low": BLUE, "info": SLATE}
FONTS = ROOT / "app" / "static" / "fonts"
_f = {}


def F(size, w="regular"):
    k = (size, w)
    if k not in _f:
        _f[k] = ImageFont.truetype(str(FONTS / {"regular": "Inter-Regular.ttf", "semibold": "Inter-SemiBold.ttf", "bold": "Inter-Bold.ttf"}[w]), size)
    return _f[k]


def clock(t):
    return f"{int(t) // 60:02d}:{int(t) % 60:02d}"


class Board:
    VID = (16, 68, 1296, 788)          # camera panel, 1280 x 720

    def __init__(self, n_slots, duration, product):
        self.n, self.dur, self.product = n_slots, duration, product
        self.base = self._base()
        self.crop_c = None

    def _card(self, d, box, title=None, sub=None, right=None):
        d.rounded_rectangle(box, 12, fill=S1, outline=BD)
        if title:
            d.text((box[0] + 18, box[1] + 14), title, font=F(16, "semibold"), fill=T1)
            if sub:
                d.text((box[0] + 26 + d.textlength(title, font=F(16, "semibold")), box[1] + 17), sub, font=F(12.5), fill=T3)
            if right:
                d.text((box[2] - 18 - d.textlength(right, font=F(12.5)), box[1] + 17), right, font=F(12.5), fill=T3)

    def _base(self):
        img = Image.new("RGB", (W, H), BG)
        d = ImageDraw.Draw(img)
        d.line((0, 56, W, 56), fill=BD)
        d.rounded_rectangle((16, 12, 48, 44), 8, fill=BLUE)
        d.polygon([(32, 18), (42, 23), (42, 35), (32, 40), (22, 35), (22, 23)], outline=(255, 255, 255), width=2)
        d.line([(22, 23), (32, 28), (42, 23)], fill=(255, 255, 255), width=2)
        d.line([(32, 28), (32, 40)], fill=(255, 255, 255), width=2)
        d.text((60, 16), "Factory Vision", font=F(18, "semibold"), fill=T1)
        x = 60 + d.textlength("Factory Vision", font=F(18, "semibold")) + 14
        d.text((x, 18), "/ Packing line", font=F(15), fill=T2)
        x += d.textlength("/ Packing line", font=F(15)) + 12
        d.text((x, 18), f"/ Pack Count QC · {self.product}", font=F(15, "semibold"), fill=T1)
        d.rounded_rectangle(self.VID, 12, fill=(0, 0, 0))
        for b in ((1308, 68, 1600, 168), (1612, 68, 1904, 168), (1308, 180, 1600, 280), (1612, 180, 1904, 280)):
            self._card(d, b)
        self._card(d, (1308, 292, 1904, 520), "Slot map")
        self._card(d, (1308, 532, 1904, 1012), "Event Log")
        self._card(d, (16, 800, 650, 1012), "Box history", right="per box yang selesai")
        self._card(d, (662, 800, 1296, 1012), "Isi box di station")
        d.rounded_rectangle((16, 1024, 1904, 1068), 10, fill=S1, outline=BD)
        d.text((32, 1036), "Event timeline", font=F(14, "semibold"), fill=T1)
        lx = 1904 - 16
        for name, col in reversed(list(zip(("High", "Medium", "Low", "Info"), (RED, AMBER, BLUE, SLATE)))):
            w = d.textlength(name, font=F(12))
            lx -= w
            d.text((lx, 1039), name, font=F(12), fill=T3)
            lx -= 16
            d.ellipse((lx, 1041, lx + 10, 1051), fill=col)
            lx -= 14
        return img

    def crop(self, frame, box):
        """A 16:9 window of the (portrait) camera picture round the box, following it smoothly."""
        h, w = frame.shape[:2]
        cw = w if w / h < 16 / 9 else int(h * 16 / 9)
        ch = int(cw * 9 / 16)
        cy_target = ((box[1] + box[3]) / 2 + 0.06 * h) if box else (self.crop_c or h / 2)
        self.crop_c = cy_target if self.crop_c is None else 0.9 * self.crop_c + 0.1 * cy_target
        y0 = int(min(max(0, self.crop_c - ch / 2), h - ch))
        x0 = (w - cw) // 2
        return frame[y0:y0 + ch, x0:x0 + cw], x0, y0

    def frame(self, cam, st, events, t, thumbs, series):
        img = self.base.copy()
        cam = cv2.resize(cam, (1280, 720), interpolation=cv2.INTER_AREA)
        img.paste(Image.fromarray(cv2.cvtColor(cam, cv2.COLOR_BGR2RGB)), (16, 68))
        mask = Image.new("L", (1280, 720), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, 1279, 719), 12, fill=255)
        bg = self.base.crop(self.VID)
        img.paste(bg, (16, 68), Image.eval(mask, lambda v: 255 - v))
        d = ImageDraw.Draw(img, "RGBA")
        n = self.n
        # header right
        txt = f"{clock(t)} / {clock(self.dur)}"
        x = W - 16 - d.textlength(txt, font=F(15, "semibold")) - 24
        d.rounded_rectangle((x - 8, 14, W - 16, 42), 8, fill=S2)
        d.text((x + 4, 18), txt, font=F(15, "semibold"), fill=T1)
        for label in ("Replay", "CAM 01"):
            w = d.textlength(label, font=F(13)) + 22
            x -= w + 18
            d.rounded_rectangle((x, 14, x + w, 42), 8, fill=S2)
            d.text((x + 11, 20), label, font=F(13), fill=T2)
        # camera chips
        self._chip(d, (30, 82), "CAM 01 · Packing station", (10, 14, 19, 220), T1, dot=BLUE)
        if st["alert"] and st["box"]:
            miss = ", ".join(s["name"] for s in st["slots"] if s["state"] == "empty")
            d.rounded_rectangle((32, 120, 1280, 196), 12, fill=(185, 28, 28, 242), outline=(252, 165, 165), width=2)
            d.text((54, 128), f"PACK TIDAK KOMPLIT · Box #{st['box']['id']} · {st['count']}/{n}", font=F(26, "bold"), fill=(255, 255, 255))
            d.text((54, 164), f"slot kosong: {miss} · tambah {n - st['count']} pack sebelum box ditutup", font=F(15), fill=(254, 226, 226))
        # KPIs
        c = st["counters"]
        cnt = st["count"]
        self._kpi(d, (1308, 68), "Box di station", f"{cnt if cnt is not None else '–'}", f"/{n}",
                  f"Box #{st['box']['id']} · {st['verdict'].lower()}" if st["box"] else "tidak ada box", RED if st["alert"] else (GREEN if cnt == n else T1), BLUE)
        self._kpi(d, (1612, 68), "Box selesai", str(c["complete"] + c["incomplete"]), "", f"{c['complete']} komplit · {c['incomplete']} kurang", T1, GREEN)
        self._kpi(d, (1308, 180), "Alert pack kurang", str(c["alerts"]), "", "ALERT AKTIF sekarang" if st["alert"] else ("tidak ada yang aktif" if c["alerts"] else "belum ada"),
                  (248, 113, 113), RED)
        self._kpi(d, (1612, 180), "Slot terisi", f"{sum(s['state'] == 'filled' for s in st['slots'])}", f"/{n}",
                  "kosong: " + (", ".join(s["name"] for s in st["slots"] if s["state"] == "empty") or "–"), T1, CYAN)
        # slot map
        sub = f"Box #{st['box']['id']} · standar {n}" if st["box"] else "menunggu box"
        d.text((1308 + 18 + d.textlength("Slot map", font=F(16, "semibold")) + 8, 309), sub, font=F(12.5), fill=T3)
        gw = (596 - 36 - 12 * (n - 1)) / n
        for k, s in enumerate(st["slots"]):
            x0 = 1326 + k * (gw + 12)
            box = (x0, 344, x0 + gw, 470)
            if s["hidden"] or s["state"] == "unknown":
                d.rounded_rectangle(box, 10, outline=CYAN, width=2)
                col, lab = CYAN, "tertutup tangan" if s["hidden"] else "membaca…"
            elif s["state"] == "filled":
                d.rounded_rectangle(box, 10, fill=(21, 128, 61))
                col, lab = (255, 255, 255), "ada pack"
            else:
                pulse = 0.5 + 0.5 * np.sin(t * 6)
                d.rounded_rectangle(box, 10, fill=(int(127 + 58 * pulse), int(29 - 1 * pulse), 29))
                col, lab = (255, 255, 255), "KOSONG"
            d.text((x0 + 14, 356), s["name"], font=F(22, "bold"), fill=col)
            d.text((x0 + 14, 426), lab, font=F(14, "semibold"), fill=col)
            if s["ratio"] is not None:
                d.text((x0 + 14, 446), f"isi {s['ratio'] * 100:.0f}%", font=F(12), fill=col)
        lx = 1326
        for name, col in (("ada pack", GREEN), ("kosong", RED), ("tertutup tangan / membaca", CYAN)):
            d.rounded_rectangle((lx, 488, lx + 12, 498), 3, fill=col)
            d.text((lx + 18, 484), name, font=F(12), fill=T3)
            lx += 30 + d.textlength(name, font=F(12))
        # event log
        shown = [e for e in events if e["t"] <= t][::-1][:5]
        d.text((1904 - 18 - d.textlength(f"{len([e for e in events if e['t'] <= t])} event", font=F(12.5)), 549),
               f"{len([e for e in events if e['t'] <= t])} event", font=F(12.5), fill=T3)
        y = 582
        for e in shown:
            col = SEV[e["severity"]]
            fill = (42, 18, 20) if e["severity"] == "high" else S2
            d.rounded_rectangle((1326, y, 1886, y + 78), 10, fill=fill)
            d.rectangle((1326, y + 6, 1329, y + 72), fill=col)
            tx = 1340
            th = thumbs.get(e["id"])
            if th is not None:
                img.paste(th, (1340, y + 7))
                tx = 1340 + th.width + 12
            d.text((tx, y + 12), e["title"][:44], font=F(14, "semibold"), fill=T1)
            d.text((tx, y + 36), e["detail"][:56], font=F(12), fill=T2)
            d.text((1886 - 12 - d.textlength(clock(e["t"]), font=F(12)), y + 12), clock(e["t"]), font=F(12), fill=T2)
            y += 86
        # box history
        d.text((34, 846), "Box", font=F(12.5), fill=T3)
        for x, h in ((120, "Selesai"), (210, "Isi"), (280, "Status"), (390, "Slot kosong"), (500, "Tindakan")):
            d.text((x, 846), h, font=F(12.5), fill=T3)
        d.line((32, 868, 634, 868), fill=BD)
        rows = st["history"][:3]
        if st["box"]:
            rows = [{"id": st["box"]["id"], "ended": None, "count": st["count"], "slots": n,
                     "status": "MEMBACA" if st["count"] is None else ("KOMPLIT" if st["count"] == n else "TIDAK KOMPLIT") , "empty":
                     [s["name"] for s in st["slots"] if s["state"] == "empty"], "live": True}] + rows
        for k, b in enumerate(rows[:4]):
            yy = 880 + 32 * k
            d.text((34, yy), f"#{b['id']}", font=F(14, "semibold"), fill=T1)
            d.text((120, yy), "di station" if b.get("live") else clock(b["ended"]), font=F(13), fill=T2 if b.get("live") else T1)
            d.text((210, yy), f"{b['count'] if b['count'] is not None else '–'}/{b['slots']}", font=F(14, "semibold"), fill=T1)
            ok = b["status"] == "KOMPLIT"
            pcol = GREEN if ok else (RED if b["status"] == "TIDAK KOMPLIT" else SLATE)
            lab = ("komplit" if ok else ("kurang" if b["status"] == "TIDAK KOMPLIT" else "membaca")) + (" (live)" if b.get("live") else "")
            w = d.textlength(lab, font=F(12, "semibold")) + 18
            d.rounded_rectangle((280, yy - 1, 280 + w, yy + 21), 11, fill=(*pcol, 50))
            d.text((289, yy + 2), lab, font=F(12, "semibold"), fill=pcol)
            d.text((390, yy), ", ".join(b["empty"]) or "–", font=F(13), fill=T1)
            act = "Lanjut seal & kirim" if ok else (f"Tahan, tambah {b['slots'] - b['count']} pack" if b["status"] == "TIDAK KOMPLIT" else "–")
            d.text((500, yy), act, font=F(13), fill=T1)
        # chart
        self._chart(d, (690, 848, 1276, 966), series, t)
        d.rounded_rectangle((690, 993, 702, 1003), 3, fill=BLUE)
        d.text((708, 989), "jumlah pack", font=F(12), fill=T3)
        d.line((800, 998, 816, 998), fill=T3, width=2)
        d.text((822, 989), f"standar {n}", font=F(12), fill=T3)
        # timeline
        x0, x1 = 170, 1600
        d.rounded_rectangle((x0, 1044, x1, 1048), 2, fill=S2)
        d.rounded_rectangle((x0, 1044, x0 + (x1 - x0) * min(1, t / self.dur), 1048), 2, fill=BLUE)
        for e in events:
            if e["t"] <= t and e["kind"] != "box_in":
                ex = x0 + (x1 - x0) * e["t"] / self.dur
                d.ellipse((ex - 6, 1040, ex + 6, 1052), fill=SEV[e["severity"]], outline=S1, width=2)
        cx = x0 + (x1 - x0) * min(1, t / self.dur)
        d.line((cx, 1034, cx, 1058), fill=T1, width=2)
        return cv2.cvtColor(np.asarray(img), cv2.COLOR_RGB2BGR)

    def _chip(self, d, xy, text, fill, col, dot=None):
        x, y = xy
        w = d.textlength(text, font=F(13, "semibold")) + (34 if dot else 20)
        d.rounded_rectangle((x, y, x + w, y + 26), 8, fill=fill)
        if dot:
            d.ellipse((x + 10, y + 9, x + 18, y + 17), fill=dot)
        d.text((x + (26 if dot else 10), y + 5), text, font=F(13, "semibold"), fill=col)

    def _kpi(self, d, xy, label, value, small, sub, vcol, icol):
        x, y = xy
        d.rounded_rectangle((x + 16, y + 16, x + 44, y + 44), 8, fill=(*icol, 40))
        d.ellipse((x + 25, y + 25, x + 35, y + 35), fill=icol)
        d.text((x + 56, y + 21), label, font=F(13), fill=T2)
        d.text((x + 16, y + 40), value, font=F(30, "bold"), fill=vcol)
        if small:
            d.text((x + 20 + d.textlength(value, font=F(30, "bold")), y + 52), small, font=F(16, "semibold"), fill=T2)
        d.text((x + 16, y + 79), sub, font=F(12), fill=T3)

    def _chart(self, d, box, series, t):
        x0, y0, x1, y1 = box
        n = self.n
        X = lambda tt: x0 + 24 + (x1 - x0 - 24) * tt / self.dur
        Y = lambda v: y1 - (y1 - y0) * v / n
        for v in range(n + 1):
            d.line((x0 + 24, Y(v), x1, Y(v)), fill=(29, 40, 51))
            d.text((x0, Y(v) - 8), str(v), font=F(11), fill=T3)
        for s in range(0, int(self.dur) + 1, 5):
            d.text((X(s) - 10, y1 + 4), clock(s), font=F(10), fill=T3)
        for xx in range(int(x0 + 24), int(x1), 12):
            d.line((xx, Y(n), xx + 6, Y(n)), fill=T3, width=1)
        pts, prev = [], None
        for tt, v in series:
            if tt > t:
                break
            if v is None:
                if len(pts) > 1:
                    self._area(d, pts, Y)
                pts, prev = [], None
                continue
            if prev is not None and prev != v:
                pts.append((X(tt), Y(prev)))
            pts.append((X(tt), Y(v)))
            prev = v
        if len(pts) > 1:
            self._area(d, pts, Y)

    def _area(self, d, pts, Y):
        d.polygon([(pts[0][0], Y(0))] + pts + [(pts[-1][0], Y(0))], fill=(59, 130, 246, 40))
        d.line(pts, fill=BLUE, width=2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--out", default="demo.mp4")
    ap.add_argument("--model", default=None)
    ap.add_argument("--fps", type=float, default=None, help="output frame rate (default: the recording's)")
    ap.add_argument("--still", type=float, nargs="*", help="only write frames at these seconds as PNG")
    a = ap.parse_args()
    st = SettingsStore(tempfile.mkdtemp(prefix="qc_demo_"))
    if a.model:
        st.s.model_path = a.model
    det = Detector(st.s.model_path, st.s.det_conf, st.s.det_iou)
    eng = Engine(st, clock=lambda: 0.0)
    cap = cv2.VideoCapture(a.video)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 1
    dur = total / fps
    board = Board(st.s.slots, dur, st.s.product)
    events, thumbs, ev_id = [], {}, 0
    tmp = Path(tempfile.mkdtemp(prefix="qc_demo_frames_"))
    proc = None
    if not a.still:
        cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", f"{fps:.3f}", "-i", "-",
               "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", a.out]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    k, t_run = 0, time.time()
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        t = k / fps
        h, w = frame.shape[:2]
        if w > st.s.process_width:
            frame = cv2.resize(frame, (st.s.process_width, int(h * st.s.process_width / w)), interpolation=cv2.INTER_AREA)
        dets = det.detect(frame)
        evs = eng.update(frame, dets, t)
        s = eng.state(t)
        ann = draw(frame, s, eng.hand_boxes, eng.track, st.s.slots)
        cam, _, _ = board.crop(ann, s["box"]["xyxy"] if s["box"] and s["box"]["xyxy"] else None)
        for e in evs:
            ev_id += 1
            dd = e.as_dict()
            dd["id"] = ev_id
            events.append(dd)
            if e.kind != "box_in":
                thumbs[ev_id] = Image.fromarray(cv2.cvtColor(cv2.resize(cam, (114, 64)), cv2.COLOR_BGR2RGB))
        out = board.frame(cam, s, events, t, thumbs, list(eng.series))
        if a.still:
            for ts in a.still:
                if abs(t - ts) < 0.5 / fps:
                    cv2.imwrite(str(Path(a.out).with_suffix("")) + f"_{ts:05.1f}.png", out)
        else:
            proc.stdin.write(out.tobytes())
        k += 1
        if k % 100 == 0:
            print(f"{k}/{total} frames, {time.time() - t_run:.0f} s", flush=True)
    if proc:
        proc.stdin.close()
        proc.wait()
    print(f"done: {k} frames in {time.time() - t_run:.0f} s -> {a.out}")
    for e in events:
        print(f"{e['t']:6.2f}s  {e['severity']:6s}  {e['title']}")


if __name__ == "__main__":
    main()

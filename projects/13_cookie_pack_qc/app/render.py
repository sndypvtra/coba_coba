"""What the system sees, drawn on the camera picture: the box (colour = verdict), each slot (green dot =
pack, red cross = empty, hollow ring = not readable now), the hands, and a status chip."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .slots import slot_cells, slot_outline

FONTS = Path(__file__).resolve().parent / "static" / "fonts"
GREEN, RED, AMBER, CYAN, SLATE, WHITE = (34, 197, 94), (239, 68, 68), (245, 158, 11), (34, 211, 238), (148, 163, 184), (255, 255, 255)
VERDICT_COLOUR = {"KOMPLIT": GREEN, "TIDAK KOMPLIT": RED, "MEMBACA": CYAN, "TANGAN DI BOX": AMBER, "MENGECEK": CYAN,
                  "BOX TERTUTUP": SLATE, "TIDAK ADA BOX": SLATE}


@lru_cache(maxsize=16)
def font(size: int, bold: bool = False):
    return ImageFont.truetype(str(FONTS / ("Inter-SemiBold.ttf" if bold else "Inter-Regular.ttf")), size)


def _bgr(c):
    return int(c[2]), int(c[1]), int(c[0])


def corner_box(img, box, colour, t=3, frac=0.22):
    x1, y1, x2, y2 = (int(v) for v in box)
    c = _bgr(colour)
    cv2.rectangle(img, (x1, y1), (x2, y2), c, 1, cv2.LINE_AA)
    lx, ly = int((x2 - x1) * frac), int((y2 - y1) * frac)
    for (ax, ay, dx, dy) in ((x1, y1, 1, 1), (x2, y1, -1, 1), (x1, y2, 1, -1), (x2, y2, -1, -1)):
        cv2.line(img, (ax, ay), (ax + dx * lx, ay), c, t, cv2.LINE_AA)
        cv2.line(img, (ax, ay), (ax, ay + dy * ly), c, t, cv2.LINE_AA)


def dashed_rect(img, box, colour, t=2, dash=10, gap=7):
    x1, y1, x2, y2 = (int(v) for v in box)
    c = _bgr(colour)
    for (ax, ay, bx, by) in ((x1, y1, x2, y1), (x2, y1, x2, y2), (x2, y2, x1, y2), (x1, y2, x1, y1)):
        length = int(np.hypot(bx - ax, by - ay))
        for s in range(0, length, dash + gap):
            e = min(length, s + dash)
            p = (int(ax + (bx - ax) * s / length), int(ay + (by - ay) * s / length))
            q = (int(ax + (bx - ax) * e / length), int(ay + (by - ay) * e / length))
            cv2.line(img, p, q, c, t, cv2.LINE_AA)


def draw(frame: np.ndarray, state: dict, hands: list, track, n_slots: int, info: str = "") -> np.ndarray:
    img = frame.copy()
    verdict = state["verdict"]
    colour = VERDICT_COLOUR.get(verdict, CYAN)
    s = max(1.0, img.shape[1] / 960)
    chips = []

    for h in hands:
        dashed_rect(img, h.box, AMBER, max(1, int(2 * s)))
        chips.append(((int(h.box[0]), int(h.box[1])), "tangan", AMBER, "lt"))

    if track is not None:
        cls, box = track
        if state["alert"]:
            over = img.copy()
            x1, y1, x2, y2 = (int(v) for v in box)
            cv2.rectangle(over, (x1, y1), (x2, y2), _bgr(RED), -1)
            img = cv2.addWeighted(over, 0.12, img, 0.88, 0)
        corner_box(img, box, colour, max(2, int(3 * s)))
        if cls == "box_open":
            for cell, outline, sl in zip(slot_cells(box, n_slots), slot_outline(box, n_slots), state["slots"]):
                ox1, oy1, ox2, oy2 = outline
                cv2.rectangle(img, (ox1, oy1), (ox2, oy2), _bgr(WHITE), 1, cv2.LINE_AA)
                cx, cy = (cell[0] + cell[2]) // 2, (cell[1] + cell[3]) // 2
                r = int(max(9, min(cell[2] - cell[0], cell[3] - cell[1]) * 0.16))
                if sl["hidden"] or sl["state"] == "unknown":
                    cv2.circle(img, (cx, cy), r, _bgr(CYAN), max(1, int(2 * s)), cv2.LINE_AA)
                elif sl["state"] == "filled":
                    cv2.circle(img, (cx, cy), r, _bgr(GREEN), -1, cv2.LINE_AA)
                    cv2.circle(img, (cx, cy), r, _bgr(WHITE), max(1, int(1.5 * s)), cv2.LINE_AA)
                    cv2.polylines(img, [np.array([(cx - r // 2, cy), (cx - r // 8, cy + r // 2 - 1), (cx + r // 2, cy - r // 3)])],
                                  False, _bgr(WHITE), max(2, int(2 * s)), cv2.LINE_AA)
                else:
                    cv2.circle(img, (cx, cy), r, _bgr(RED), -1, cv2.LINE_AA)
                    cv2.circle(img, (cx, cy), r, _bgr(WHITE), max(1, int(1.5 * s)), cv2.LINE_AA)
                    d = int(r * 0.45)
                    cv2.line(img, (cx - d, cy - d), (cx + d, cy + d), _bgr(WHITE), max(2, int(2.5 * s)), cv2.LINE_AA)
                    cv2.line(img, (cx + d, cy - d), (cx - d, cy + d), _bgr(WHITE), max(2, int(2.5 * s)), cv2.LINE_AA)
                chips.append(((ox1 + 4, oy2 - 4), sl["name"], (15, 23, 42), "lb"))
        b = state["box"]
        cnt = state["count"]
        label = f"Box #{b['id']}" if b else "Box"
        if cls == "box_open":
            label += f" · {cnt if cnt is not None else '–'}/{n_slots} · {verdict.lower()}"
        else:
            label += " · tertutup"
        chips.append(((int(box[0]), int(box[1]) - 6), label, colour, "lb"))

    # text with Pillow (Inter), once per frame
    pil = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
    d = ImageDraw.Draw(pil, "RGBA")
    fs = int(13 * s)
    for (x, y), text, col, anchor in chips:
        f = font(fs, True)
        tw = d.textlength(text, font=f)
        pad = int(6 * s)
        h = fs + 2 * pad - 2
        if anchor == "lb":
            box = (x, y - h, x + tw + 2 * pad, y)
        else:
            box = (x, y, x + tw + 2 * pad, y + h)
        dark = sum(col) < 200
        d.rounded_rectangle(box, radius=int(6 * s), fill=(*col, 235))
        d.text((box[0] + pad, box[1] + pad - 2), text, font=f, fill=(255, 255, 255) if dark or col in (RED, SLATE) else (10, 14, 19))
    if info:
        f = font(int(12 * s), True)
        tw = d.textlength(info, font=f)
        pad = int(6 * s)
        d.rounded_rectangle((img.shape[1] - tw - 3 * pad, pad, img.shape[1] - pad, pad + int(12 * s) + 2 * pad), radius=int(6 * s),
                            fill=(10, 14, 19, 200))
        d.text((img.shape[1] - tw - 2 * pad, 2 * pad - 2), info, font=f, fill=(233, 238, 244))
    return cv2.cvtColor(np.asarray(pil), cv2.COLOR_RGB2BGR)

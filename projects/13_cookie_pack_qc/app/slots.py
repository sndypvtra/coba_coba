"""Where the slots are inside the box, and whether a slot holds a pack.

The box body (without the lid) is found by the detector. Its long side holds the slots one after another;
the two end panels (the printed label and the cookie picture) are not slots. A slot holds a pack when enough of
its middle is pack-coloured: the red wrapper or the yellow cookie. Empty cardboard, even in shadow, is a dull
beige-grey, so the two are far apart in Lab colour (a* = red, b* = yellow), and a short calibration with the
operator's own camera puts the threshold between them.
"""

from __future__ import annotations

import cv2
import numpy as np

END_PANEL = 0.09        # each end panel, as a share of the box length
SIDE_MARGIN = (0.18, 0.07)   # back wall (hinge side) and front edge, as a share of the box width
INSET = (0.15, 0.12)    # what is left out round each slot cell (long, short axis): pack edges, slot walls


def slot_cells(box: tuple[float, float, float, float], n: int) -> list[tuple[int, int, int, int]]:
    """The reading area of each slot, in order along the box: left to right, or top to bottom if the box stands
    upright in the picture."""
    x1, y1, x2, y2 = box
    w, h = x2 - x1, y2 - y1
    cells = []
    if w >= h:
        a1, a2 = x1 + END_PANEL * w, x2 - END_PANEL * w
        b1, b2 = y1 + SIDE_MARGIN[0] * h, y2 - SIDE_MARGIN[1] * h
        step = (a2 - a1) / n
        for k in range(n):
            c1, c2 = a1 + k * step, a1 + (k + 1) * step
            m1, m2 = INSET[0] * step, INSET[1] * (b2 - b1)
            cells.append((int(c1 + m1), int(b1 + m2), int(c2 - m1), int(b2 - m2)))
    else:
        a1, a2 = y1 + END_PANEL * h, y2 - END_PANEL * h
        m = (SIDE_MARGIN[0] + SIDE_MARGIN[1]) / 2               # upright: which side the lid is on is unknown
        b1, b2 = x1 + m * w, x2 - m * w
        step = (a2 - a1) / n
        for k in range(n):
            c1, c2 = a1 + k * step, a1 + (k + 1) * step
            m1, m2 = INSET[0] * step, INSET[1] * (b2 - b1)
            cells.append((int(b1 + m2), int(c1 + m1), int(b2 - m2), int(c2 - m1)))
    return cells


def slot_outline(box, n) -> list[tuple[int, int, int, int]]:
    """The whole slot cells (for drawing), without the inset."""
    x1, y1, x2, y2 = box
    w, h = x2 - x1, y2 - y1
    out = []
    if w >= h:
        a1, a2 = x1 + END_PANEL * w, x2 - END_PANEL * w
        step = (a2 - a1) / n
        for k in range(n):
            out.append((int(a1 + k * step), int(y1 + SIDE_MARGIN[0] * h), int(a1 + (k + 1) * step), int(y2 - SIDE_MARGIN[1] * h)))
    else:
        a1, a2 = y1 + END_PANEL * h, y2 - END_PANEL * h
        step = (a2 - a1) / n
        m = (SIDE_MARGIN[0] + SIDE_MARGIN[1]) / 2
        for k in range(n):
            out.append((int(x1 + m * w), int(a1 + k * step), int(x2 - m * w), int(a1 + (k + 1) * step)))
    return out


def pack_mask(lab: np.ndarray) -> np.ndarray:
    """Pack-coloured pixels in a Lab image (OpenCV 8-bit Lab: a*, b* offset by 128)."""
    L, A, B = lab[..., 0], lab[..., 1], lab[..., 2]
    return (A > 141) | ((B > 156) & (L > 150))


def fill_ratio(img_bgr: np.ndarray, cell: tuple[int, int, int, int]) -> float:
    x1, y1, x2, y2 = cell
    H, W = img_bgr.shape[:2]
    x1, y1, x2, y2 = max(0, x1), max(0, y1), min(W, x2), min(H, y2)
    if x2 - x1 < 4 or y2 - y1 < 4:
        return float("nan")
    lab = cv2.cvtColor(img_bgr[y1:y2, x1:x2], cv2.COLOR_BGR2LAB)
    return float(pack_mask(lab).mean())


def overlap(cell, box) -> float:
    """Share of the cell covered by the box."""
    x1, y1 = max(cell[0], box[0]), max(cell[1], box[1])
    x2, y2 = min(cell[2], box[2]), min(cell[3], box[3])
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    area = max(1.0, (cell[2] - cell[0]) * (cell[3] - cell[1]))
    return inter / area


def slot_name(k: int) -> str:
    return f"S{k + 1}"

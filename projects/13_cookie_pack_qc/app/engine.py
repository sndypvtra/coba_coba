"""The QC logic: from detections and slot readings to the verdict on the box at the station and the alerts.

One box at a time stands under the camera. For that box:
- each slot is read only while no hand covers it, and changes state only after reading the same for
  `slot_confirm_s` (a hand passing over, a shadow or a blurred frame does not flip it);
- the box is judged only when no hand has been over it for `settle_s` (the worker is not mid-way through
  putting a pack in or taking one out);
- a box that stays incomplete for `alert_after_s` raises the alert, once per missing set; it is cleared
  (with an event) when the box is complete again;
- the box's record is closed when its lid is shut, when it leaves the picture for `box_gone_s`, or when the
  operator presses "Box selesai"; the record keeps the last judged count and the empty slots.
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass, field

from .detector import Det
from .slots import fill_ratio, overlap, slot_cells, slot_name


@dataclass
class Slot:
    state: str = "unknown"          # filled / empty / unknown
    candidate: str = "unknown"
    since: float = 0.0
    ratio: float = float("nan")
    hidden: bool = False


@dataclass
class Event:
    t: float
    kind: str
    severity: str                   # high / medium / low / info
    title: str
    detail: str
    box: int | None
    snapshot: str | None = None
    id: int | None = None

    def as_dict(self) -> dict:
        return {"id": self.id, "t": self.t, "kind": self.kind, "severity": self.severity, "title": self.title,
                "detail": self.detail, "box": self.box, "snapshot": self.snapshot}


@dataclass
class BoxRecord:
    id: int
    started: float
    ended: float | None = None
    opened: bool = False
    status: str = "MEMBACA"         # KOMPLIT / TIDAK KOMPLIT / TIDAK DIPERIKSA
    count: int | None = None
    slots: int = 3
    empty: list[str] = field(default_factory=list)
    alerts: int = 0
    end_reason: str = ""

    def as_dict(self) -> dict:
        return {"id": self.id, "started": self.started, "ended": self.ended, "status": self.status, "count": self.count,
                "slots": self.slots, "empty": self.empty, "alerts": self.alerts, "end_reason": self.end_reason,
                "action": self.action()}

    def action(self) -> str:
        if self.status == "KOMPLIT":
            return "Lanjut seal & kirim"
        if self.status == "TIDAK KOMPLIT" and self.count is not None:
            return f"Tahan, tambah {self.slots - self.count} pack"
        return "Periksa ulang"


class Engine:
    def __init__(self, settings, next_box_id: int = 1, clock=time.time):
        self.st = settings                    # SettingsStore
        self.clock = clock
        self.next_id = next_box_id
        self.reset_box()
        self.box: BoxRecord | None = None
        self.track: tuple | None = None       # (cls, smoothed box)
        self.last_box_seen = -1e9
        self.last_hand = -1e9
        self.hand_boxes: list[Det] = []
        self.history: list[BoxRecord] = []
        self.counters = {"boxes": 0, "complete": 0, "incomplete": 0, "unchecked": 0, "alerts": 0}
        self.series: list[tuple[float, int | None]] = []

    # ------------------------------------------------------------------ per box
    def reset_box(self):
        n = self.st.s.slots
        self.slots = [Slot() for _ in range(n)]
        self.incomplete_since: float | None = None
        self.alert_active = False
        self.alert_missing: tuple = ()
        self.verified_complete = False
        self.closed_since: float | None = None
        self.judged_count: int | None = None
        self.judged_empty: list[str] = []

    def _start_box(self, t: float, cls: str) -> list[Event]:
        self.reset_box()
        self.box = BoxRecord(self.next_id, t, slots=self.st.s.slots, opened=(cls == "box_open"))
        self.next_id += 1
        state = "terbuka" if cls == "box_open" else "tertutup"
        return [Event(t, "box_in", "info", f"Box #{self.box.id} masuk station", f"box {state} · {self.st.s.product}", self.box.id)]

    def _end_box(self, t: float, reason: str) -> list[Event]:
        b = self.box
        if b is None:
            return []
        b.ended = t
        b.end_reason = reason
        if not b.opened or self.judged_count is None:
            b.status, b.count = "TIDAK DIPERIKSA", None
            self.counters["unchecked"] += 1
            ev = [Event(t, "box_out", "low", f"Box #{b.id} keluar tanpa diperiksa", f"{reason} · isi belum terbaca", b.id)]
        else:
            b.count, b.empty = self.judged_count, list(self.judged_empty)
            n = b.slots
            if b.count == n:
                b.status = "KOMPLIT"
                self.counters["complete"] += 1
                ev = [Event(t, "box_out", "info", f"Box #{b.id} komplit {n}/{n}", f"{reason} · lanjut seal", b.id)]
            else:
                b.status = "TIDAK KOMPLIT"
                self.counters["incomplete"] += 1
                ev = [Event(t, "box_short", "high", f"Box #{b.id} {reason} TIDAK KOMPLIT {b.count}/{n}",
                            f"slot kosong: {', '.join(b.empty)} · tahan, tambah {n - b.count} pack", b.id)]
        self.counters["boxes"] += 1
        self.history.insert(0, b)
        del self.history[200:]
        self.box = None
        self.track = None
        self.reset_box()
        return ev

    def finish_box(self, reason: str = "diselesaikan operator") -> list[Event]:
        return self._end_box(self.clock(), reason)

    # ------------------------------------------------------------------ per frame
    def update(self, frame, dets: list[Det], t: float | None = None) -> list[Event]:
        t = self.clock() if t is None else t
        s = self.st.s
        events: list[Event] = []
        if len(self.slots) != s.slots and self.box is None:
            self.reset_box()

        boxes = [d for d in dets if d.cls in ("box_open", "box_closed")]
        self.hand_boxes = [d for d in dets if d.cls == "hand"]
        chosen = self._choose(boxes)

        if chosen is not None:
            self.last_box_seen = t
            if self.box is None:
                events += self._start_box(t, chosen.cls)
            self.track = (chosen.cls, self._smooth(chosen.box))
            if chosen.cls == "box_open" and not self.box.opened:
                self.box.opened = True
                events.append(Event(t, "box_open", "info", f"Box #{self.box.id} dibuka", "mulai cek isi", self.box.id))
            # the lid shut on a box that was read: its record closes (seen closed for a moment, not one frame)
            if chosen.cls == "box_closed" and self.box.opened and self.judged_count is not None:
                if self.closed_since is None:
                    self.closed_since = t
                if t - self.closed_since >= 0.6:
                    events += self._end_box(t, "ditutup")
                    return events
            else:
                self.closed_since = None
        elif self.box is not None and t - self.last_box_seen > s.box_gone_s:
            events += self._end_box(t, "keluar station")
            return events

        if self.box is None or self.track is None:
            self._sample(t, None)
            return events
        if chosen is None:                      # box not seen in this frame (covered, blurred, leaving): hold
            self._sample(t, self.count() if self.known() else None)
            return events

        box_xyxy = self.track[1]
        if self.track[0] == "box_open":
            events += self._read_slots(frame, box_xyxy, t)
            # a hand over a slot means the worker is putting a pack in or taking one out: wait. A hand only
            # holding the box by its end, or resting beside it, does not stop the check.
            if any(sl.hidden for sl in self.slots):
                self.last_hand = t
            events += self._judge(t, frame)
        self._sample(t, self.count() if self.known() else None)
        return events

    def _choose(self, boxes: list[Det]) -> Det | None:
        if not boxes:
            return None
        if self.track is not None:                             # keep following the same box
            prev = self.track[1]
            best = max(boxes, key=lambda d: _iou(d.box, prev))
            if _iou(best.box, prev) > 0.3:
                return best
        return max(boxes, key=lambda d: (d.cls == "box_open", d.conf))

    def _smooth(self, b):
        if self.track is None or _iou(self.track[1], b) < 0.3:
            return tuple(b)
        a = 0.55
        return tuple(a * n + (1 - a) * o for n, o in zip(b, self.track[1]))

    def _read_slots(self, frame, box_xyxy, t) -> list[Event]:
        s = self.st.s
        thr = self.st.thresholds()
        h = s.hysteresis / 2
        events = []
        for k, (slot, cell) in enumerate(zip(self.slots, slot_cells(box_xyxy, s.slots))):
            slot.hidden = any(overlap(cell, d.box) > s.hand_overlap for d in self.hand_boxes)
            slot.ratio = fill_ratio(frame, cell)
            if slot.hidden or math.isnan(slot.ratio):
                raw = "unknown"
            elif slot.state == "filled":
                raw = "empty" if slot.ratio < thr[k] - h else "filled"
            elif slot.state == "empty":
                raw = "filled" if slot.ratio > thr[k] + h else "empty"
            else:
                raw = "filled" if slot.ratio >= thr[k] else "empty"
            if raw == "unknown":
                continue
            if raw != slot.candidate:
                slot.candidate, slot.since = raw, t
            if slot.candidate != slot.state and t - slot.since >= s.slot_confirm_s:
                before, slot.state = slot.state, slot.candidate
                if before != "unknown":
                    if slot.state == "empty":
                        events.append(Event(t, "pack_out", "medium", f"Pack diambil · slot {slot_name(k)}",
                                            f"Box #{self.box.id} · sisa {self.count()}/{s.slots}", self.box.id))
                    else:
                        events.append(Event(t, "pack_in", "low", f"Pack masuk · slot {slot_name(k)}",
                                            f"Box #{self.box.id} · isi {self.count()}/{s.slots}", self.box.id))
        return events

    def _judge(self, t, frame) -> list[Event]:
        s = self.st.s
        events = []
        if not self.settled(t) or not self.known():
            self.incomplete_since = None
            return events
        n, c = s.slots, self.count()
        self.judged_count, self.judged_empty = c, self.empty_slots()
        if c < n:
            if self.incomplete_since is None:
                self.incomplete_since = t
            missing = tuple(self.empty_slots())
            if t - self.incomplete_since >= s.alert_after_s and (not self.alert_active or missing != self.alert_missing):
                self.alert_active, self.alert_missing = True, missing
                self.box.alerts += 1
                self.counters["alerts"] += 1
                events.append(Event(t, "alert_short", "high", f"PACK TIDAK KOMPLIT · Box #{self.box.id} {c}/{n}",
                                    f"slot kosong: {', '.join(missing)} · kurang {n - c} pack", self.box.id))
        else:
            self.incomplete_since = None
            if self.alert_active:
                self.alert_active, self.alert_missing = False, ()
                events.append(Event(t, "alert_clear", "info", f"Box #{self.box.id} komplit lagi {n}/{n}",
                                    "alert selesai", self.box.id))
            elif not self.verified_complete:
                events.append(Event(t, "box_ok", "info", f"Box #{self.box.id} komplit {n}/{n}", "isi sesuai standar", self.box.id))
            self.verified_complete = True
        return events

    # ------------------------------------------------------------------ queries
    def settled(self, t) -> bool:
        return t - self.last_hand >= self.st.s.settle_s

    def known(self) -> bool:
        return all(sl.state != "unknown" for sl in self.slots)

    def count(self) -> int:
        return sum(sl.state == "filled" for sl in self.slots)

    def empty_slots(self) -> list[str]:
        return [slot_name(k) for k, sl in enumerate(self.slots) if sl.state == "empty"]

    def verdict(self, t) -> str:
        if self.box is None:
            return "TIDAK ADA BOX"
        if self.track and self.track[0] == "box_closed":
            return "BOX TERTUTUP"
        if self.alert_active:                   # an open alert stays the headline until the box is complete
            return "TIDAK KOMPLIT"
        if not self.known():
            return "MEMBACA"
        if not self.settled(t):
            return "TANGAN DI BOX"
        return "KOMPLIT" if self.count() == self.st.s.slots else "MENGECEK"

    def _sample(self, t, v):
        if self.series and t - self.series[-1][0] < 0.25:
            return
        self.series.append((t, v))
        cut = t - 600
        while self.series and self.series[0][0] < cut:
            self.series.pop(0)

    def state(self, t: float | None = None) -> dict:
        t = self.clock() if t is None else t
        n = self.st.s.slots
        b = self.box
        return {
            "t": t,
            "verdict": self.verdict(t),
            "alert": self.alert_active,
            "box": None if b is None else {"id": b.id, "open": bool(self.track and self.track[0] == "box_open"),
                                           "started": b.started, "alerts": b.alerts,
                                           "xyxy": [round(v, 1) for v in self.track[1]] if self.track else None},
            "count": self.count() if self.known() else None,
            "slots_total": n,
            "slots": [{"name": slot_name(k), "state": sl.state, "hidden": sl.hidden,
                       "ratio": None if math.isnan(sl.ratio) else round(sl.ratio, 3)} for k, sl in enumerate(self.slots)],
            "hand": bool(self.hand_boxes),
            "settled": self.settled(t),
            "counters": dict(self.counters),
            "history": [h.as_dict() for h in self.history[:12]],
            "series": [[round(a, 2), c] for a, c in self.series[-480:]],
        }


def _iou(a, b) -> float:
    x1, y1 = max(a[0], b[0]), max(a[1], b[1])
    x2, y2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    ua = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / ua if ua > 0 else 0.0

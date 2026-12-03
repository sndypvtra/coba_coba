"""Events and box records in SQLite, snapshots as JPEG files, both under the data folder (a Docker volume)."""

from __future__ import annotations

import csv
import io
import sqlite3
import threading
import time
from pathlib import Path

import cv2


class Store:
    def __init__(self, data_dir: str):
        self.dir = Path(data_dir)
        self.snap_dir = self.dir / "snapshots"
        self.snap_dir.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(str(self.dir / "qc.db"), check_same_thread=False)
        self.lock = threading.Lock()
        with self.lock:
            self.db.executescript("""
                CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY AUTOINCREMENT, t REAL, kind TEXT, severity TEXT,
                    title TEXT, detail TEXT, box INTEGER, snapshot TEXT);
                CREATE TABLE IF NOT EXISTS boxes (id INTEGER PRIMARY KEY, started REAL, ended REAL, status TEXT, count INTEGER,
                    slots INTEGER, empty TEXT, alerts INTEGER, end_reason TEXT);
                CREATE INDEX IF NOT EXISTS ev_t ON events(t);
            """)
            self.db.commit()

    def next_box_id(self) -> int:
        with self.lock:
            r = self.db.execute("SELECT MAX(id) FROM boxes").fetchone()[0]
        return (r or 0) + 1

    def add_event(self, ev, frame=None) -> None:
        if frame is not None:
            name = f"{time.strftime('%Y%m%d_%H%M%S', time.localtime(ev.t))}_{ev.kind}_{int(ev.t * 1000) % 1000:03d}.jpg"
            h, w = frame.shape[:2]
            small = cv2.resize(frame, (640, int(640 * h / w))) if w > 640 else frame
            cv2.imwrite(str(self.snap_dir / name), small, [cv2.IMWRITE_JPEG_QUALITY, 85])
            ev.snapshot = name
        with self.lock:
            cur = self.db.execute("INSERT INTO events (t, kind, severity, title, detail, box, snapshot) VALUES (?,?,?,?,?,?,?)",
                                  (ev.t, ev.kind, ev.severity, ev.title, ev.detail, ev.box, ev.snapshot))
            ev.id = cur.lastrowid
            self.db.commit()

    def add_box(self, b) -> None:
        with self.lock:
            self.db.execute("INSERT OR REPLACE INTO boxes VALUES (?,?,?,?,?,?,?,?,?)",
                            (b.id, b.started, b.ended, b.status, b.count, b.slots, ",".join(b.empty), b.alerts, b.end_reason))
            self.db.commit()

    def events(self, limit: int = 50, since_id: int = 0) -> list[dict]:
        with self.lock:
            rows = self.db.execute("SELECT id, t, kind, severity, title, detail, box, snapshot FROM events WHERE id > ? "
                                   "ORDER BY id DESC LIMIT ?", (since_id, limit)).fetchall()
        keys = ("id", "t", "kind", "severity", "title", "detail", "box", "snapshot")
        return [dict(zip(keys, r)) for r in rows]

    def boxes(self, limit: int = 50) -> list[dict]:
        with self.lock:
            rows = self.db.execute("SELECT * FROM boxes ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        keys = ("id", "started", "ended", "status", "count", "slots", "empty", "alerts", "end_reason")
        out = []
        for r in rows:
            d = dict(zip(keys, r))
            d["empty"] = [e for e in (d["empty"] or "").split(",") if e]
            out.append(d)
        return out

    def stats(self) -> dict:
        with self.lock:
            rows = self.db.execute("SELECT status, COUNT(*) FROM boxes GROUP BY status").fetchall()
            alerts = self.db.execute("SELECT COUNT(*) FROM events WHERE kind = 'alert_short'").fetchone()[0]
        d = dict(rows)
        total = sum(d.values())
        return {"boxes": total, "complete": d.get("KOMPLIT", 0), "incomplete": d.get("TIDAK KOMPLIT", 0),
                "unchecked": d.get("TIDAK DIPERIKSA", 0), "alerts": alerts}

    def boxes_csv(self) -> str:
        buf = io.StringIO()
        w = csv.writer(buf, delimiter=";")
        w.writerow(["box", "mulai", "selesai", "status", "isi", "slot", "slot_kosong", "alert", "cara_selesai"])
        for b in reversed(self.boxes(100000)):
            fmt = lambda t: time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(t)) if t else ""
            w.writerow([b["id"], fmt(b["started"]), fmt(b["ended"]), b["status"], b["count"] if b["count"] is not None else "",
                        b["slots"], " ".join(b["empty"]), b["alerts"], b["end_reason"]])
        return "﻿" + buf.getvalue()

    def clear(self) -> None:
        with self.lock:
            self.db.executescript("DELETE FROM events; DELETE FROM boxes;")
            self.db.commit()
        for f in self.snap_dir.glob("*.jpg"):
            f.unlink(missing_ok=True)

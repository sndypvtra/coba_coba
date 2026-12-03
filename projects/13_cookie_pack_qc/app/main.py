"""FastAPI service: the dashboard, the live annotated stream, the state over a WebSocket, the browser camera
upload, and a small REST API (settings, calibration, events, boxes, CSV export, single-frame check)."""

from __future__ import annotations

import asyncio
import logging
import os
import time
from contextlib import asynccontextmanager
from pathlib import Path

import cv2
import numpy as np
from fastapi import FastAPI, File, HTTPException, Request, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .config import SettingsStore
from .pipeline import Pipeline
from .store import Store

logging.basicConfig(level=os.environ.get("QC_LOG", "INFO"), format="%(asctime)s %(levelname)s %(name)s: %(message)s")
STATIC = Path(__file__).resolve().parent / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = SettingsStore()
    store = Store(settings.s.data_dir)
    pipe = Pipeline(settings, store)
    pipe.start()
    app.state.settings, app.state.store, app.state.pipe = settings, store, pipe
    yield
    pipe.stop()


app = FastAPI(title="Pack Count QC · cookie box", version="1.0.0", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=STATIC), name="static")


def pipe(request_or_ws) -> Pipeline:
    return request_or_ws.app.state.pipe


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(STATIC / "index.html", headers={"Cache-Control": "no-store"})


@app.get("/healthz")
def health(request: Request):
    p = pipe(request)
    return {"ok": True, "fps": round(p.fps, 1), "infer_ms": round(p.infer_ms, 1), "source": p.source.label,
            "source_error": p.source.error}


@app.get("/stream.mjpg")
async def stream(request: Request):
    """The annotated camera picture as MJPEG (an <img> shows it directly)."""
    p = pipe(request)

    async def gen():
        last = -1
        while not await request.is_disconnected():
            if p.jpeg_seq != last:
                last = p.jpeg_seq
                frame = p.jpeg
                yield b"--frame\r\nContent-Type: image/jpeg\r\nContent-Length: " + str(len(frame)).encode() + b"\r\n\r\n" + frame + b"\r\n"
            await asyncio.sleep(0.03)

    return StreamingResponse(gen(), media_type="multipart/x-mixed-replace; boundary=frame",
                             headers={"Cache-Control": "no-store"})


@app.get("/snapshot.jpg")
def snapshot(request: Request):
    return Response(pipe(request).jpeg, media_type="image/jpeg", headers={"Cache-Control": "no-store"})


@app.get("/api/state")
def state(request: Request):
    return pipe(request).state


@app.websocket("/ws")
async def ws_state(ws: WebSocket):
    """Pushes the state whenever it changes (at most ~8 times a second) and every new event."""
    await ws.accept()
    p = pipe(ws)
    last, sent_events = -1, len(p.new_events)
    try:
        while True:
            if p.state_seq != last:
                last = p.state_seq
                evs = p.new_events[sent_events:] if sent_events <= len(p.new_events) else p.new_events[-5:]
                sent_events = len(p.new_events)
                await ws.send_json({"state": p.state, "events": evs})
            await asyncio.sleep(0.12)
    except (WebSocketDisconnect, RuntimeError):
        return


@app.websocket("/ws/camera")
async def ws_camera(ws: WebSocket):
    """The dashboard sends its camera here, one JPEG per message."""
    await ws.accept()
    p = pipe(ws)
    if p.source.kind != "browser":
        p.set_source("browser")
        p.settings.update({"source": "browser"})
    try:
        while True:
            msg = await ws.receive()
            if msg.get("type") == "websocket.disconnect":
                return
            data = msg.get("bytes")
            if data:
                p.push_frame(data)
    except (WebSocketDisconnect, RuntimeError):
        return


@app.get("/api/events")
def events(request: Request, limit: int = 50, since_id: int = 0):
    return request.app.state.store.events(min(limit, 500), since_id)


@app.get("/api/boxes")
def boxes(request: Request, limit: int = 50):
    return request.app.state.store.boxes(min(limit, 1000))


@app.get("/api/export.csv")
def export_csv(request: Request):
    data = request.app.state.store.boxes_csv()
    name = time.strftime("pack_qc_%Y%m%d_%H%M.csv")
    return PlainTextResponse(data, media_type="text/csv", headers={"Content-Disposition": f'attachment; filename="{name}"'})


@app.get("/api/snapshots/{name}")
def snapshot_file(request: Request, name: str):
    if "/" in name or ".." in name or not name.endswith(".jpg"):
        raise HTTPException(400, "nama file tidak valid")
    f = request.app.state.store.snap_dir / name
    if not f.exists():
        raise HTTPException(404, "tidak ada")
    return FileResponse(f, media_type="image/jpeg")


@app.get("/api/settings")
def get_settings(request: Request):
    return request.app.state.settings.s.public()


@app.put("/api/settings")
def put_settings(request: Request, changes: dict):
    p = pipe(request)
    old_source = p.settings.s.source
    try:
        out = p.settings.update(changes)
    except ValueError as e:
        raise HTTPException(400, str(e))
    if "source" in changes and changes["source"] != old_source:
        p.set_source(changes["source"])
    return out


class SourceIn(BaseModel):
    source: str


@app.post("/api/source")
def set_source(request: Request, body: SourceIn):
    p = pipe(request)
    p.settings.update({"source": body.source})
    p.set_source(body.source)
    return {"source": body.source}


class CalIn(BaseModel):
    kind: str
    seconds: float = 2.0


@app.post("/api/calibrate")
def calibrate(request: Request, body: CalIn):
    try:
        pipe(request).start_calibration(body.kind, max(0.5, min(10.0, body.seconds)))
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {"started": body.kind}


@app.get("/api/calibrate")
def calibration(request: Request):
    p = pipe(request)
    return {"status": p.calibration_status(), "calibration": p.settings.calibration, "thresholds": p.settings.thresholds()}


@app.delete("/api/calibrate")
def calibration_reset(request: Request):
    pipe(request).settings.save_calibration({})
    return {"calibration": {}}


@app.post("/api/box/finish")
def finish_box(request: Request):
    """'Box selesai': close the record of the box at the station now (instead of waiting for it to leave)."""
    pipe(request).finish_box()
    return {"ok": True}


@app.post("/api/reset")
def reset(request: Request):
    """New shift: clears events, box records and snapshots."""
    p = pipe(request)
    with p._lock:
        request.app.state.store.clear()
        p.engine.counters = {"boxes": 0, "complete": 0, "incomplete": 0, "unchecked": 0, "alerts": 0}
        p.engine.history.clear()
        p.engine.series.clear()
        p.history = []
        p.new_events.clear()
    return {"ok": True}


@app.post("/api/check")
async def check(request: Request, image: UploadFile = File(...)):
    """One picture in, the reading out (for tests and other systems). Does not touch the live state."""
    from .detector import Det  # noqa: F401
    from .slots import fill_ratio, slot_cells
    data = await image.read()
    frame = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    if frame is None:
        raise HTTPException(400, "bukan gambar")
    p = pipe(request)
    s = p.settings.s
    h, w = frame.shape[:2]
    if w > s.process_width:
        frame = cv2.resize(frame, (s.process_width, int(h * s.process_width / w)))
    dets = p.detector.detect(frame)
    boxes = [d for d in dets if d.cls == "box_open"]
    out = {"detections": [d.as_dict() for d in dets], "slots": None, "count": None}
    if boxes:
        thr = p.settings.thresholds()
        hands = [d for d in dets if d.cls == "hand"]
        from .slots import overlap
        cells = slot_cells(boxes[0].box, s.slots)
        sl = []
        for k, c in enumerate(cells):
            r = fill_ratio(frame, c)
            hidden = any(overlap(c, d.box) > s.hand_overlap for d in hands)
            sl.append({"name": f"S{k + 1}", "ratio": round(r, 3), "state": "unknown" if hidden else ("filled" if r >= thr[k] else "empty")})
        out["slots"] = sl
        if all(x["state"] != "unknown" for x in sl):
            out["count"] = sum(x["state"] == "filled" for x in sl)
            out["complete"] = out["count"] == s.slots
    return JSONResponse(out)

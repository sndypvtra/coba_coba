"""The service end to end with the real model: started on a generated clip, then every endpoint."""

import os
import time

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    d = tmp_path_factory.mktemp("qc")
    clip = d / "clip.mp4"
    w = cv2.VideoWriter(str(clip), cv2.VideoWriter_fourcc(*"mp4v"), 10, (640, 360))
    for k in range(30):
        img = np.full((360, 640, 3), (200, 200, 200), np.uint8)
        cv2.putText(img, str(k), (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 2, (0, 0, 0), 3)
        w.write(img)
    w.release()
    os.environ.update({"QC_DATA_DIR": str(d / "data"), "QC_SOURCE": f"file:{clip}"})
    from app.main import app
    with TestClient(app) as c:
        t0 = time.time()
        while time.time() - t0 < 10 and c.get("/healthz").json()["fps"] == 0:
            time.sleep(0.2)
        yield c


def test_health_and_state(client):
    h = client.get("/healthz").json()
    assert h["ok"] and h["fps"] > 0 and h["source"] == "Rekaman"
    s = client.get("/api/state").json()
    assert s["verdict"] == "TIDAK ADA BOX" and s["slots_total"] == 3 and len(s["slots"]) == 3


def test_dashboard_and_stream(client):
    assert "Pack Count QC" in client.get("/").text
    r = client.get("/snapshot.jpg")
    assert r.headers["content-type"] == "image/jpeg" and r.content[:2] == b"\xff\xd8"


def test_settings_roundtrip_and_validation(client):
    assert client.put("/api/settings", json={"alert_after_s": 1.5}).json()["alert_after_s"] == 1.5
    assert client.get("/api/settings").json()["alert_after_s"] == 1.5
    assert client.put("/api/settings", json={"model_path": "x"}).status_code == 400


def test_check_one_picture(client):
    img = np.full((360, 640, 3), (200, 200, 200), np.uint8)
    r = client.post("/api/check", files={"image": ("a.jpg", cv2.imencode(".jpg", img)[1].tobytes(), "image/jpeg")})
    assert r.status_code == 200 and r.json()["detections"] == []
    assert client.post("/api/check", files={"image": ("a.txt", b"not an image", "text/plain")}).status_code == 400


def test_calibration_needs_a_box(client):
    assert client.post("/api/calibrate", json={"kind": "full", "seconds": 0.5}).status_code == 200
    time.sleep(1.0)
    st = client.get("/api/calibrate").json()["status"]
    assert st["status"].startswith("gagal")
    assert client.post("/api/calibrate", json={"kind": "half"}).status_code == 400


def test_websocket_pushes_state(client):
    with client.websocket_connect("/ws") as ws:
        msg = ws.receive_json()
        assert "state" in msg and msg["state"]["slots_total"] == 3


def test_snapshot_names_are_checked(client):
    assert client.get("/api/snapshots/..%2Fqc.db").status_code in (400, 404)
    assert client.get("/api/events").status_code == 200 and client.get("/api/boxes").status_code == 200
    assert client.get("/api/export.csv").text.startswith("﻿box;")

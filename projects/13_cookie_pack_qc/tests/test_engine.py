"""The station logic on synthetic frames: a box drawn with red packs or beige empty slots, detections given
directly, the clock driven by the test."""

import numpy as np
import pytest

from app.config import SettingsStore
from app.detector import Det
from app.engine import Engine
from app.slots import fill_ratio, slot_cells, slot_outline

BOX = (100.0, 200.0, 820.0, 470.0)            # x1, y1, x2, y2: a box lying across the picture
RED = (40, 40, 200)                            # BGR: the wrapper
BEIGE = (150, 175, 190)                        # empty cardboard
SHADOW = (68, 86, 105)                         # empty cardboard in shadow


def frame(filled: list[bool], empty_colour=BEIGE) -> np.ndarray:
    img = np.full((540, 960, 3), (200, 200, 200), np.uint8)
    x1, y1, x2, y2 = (int(v) for v in BOX)
    img[y1:y2, x1:x2] = (60, 120, 230)         # orange print round the slots
    for on, (a, b, c, d) in zip(filled, slot_outline(BOX, len(filled))):
        img[b:d, a:c] = RED if on else empty_colour
    return img


@pytest.fixture
def eng(tmp_path):
    st = SettingsStore(str(tmp_path))
    return Engine(st, clock=lambda: 0.0)


def run(eng, frames_and_dets, t0, dt=0.1):
    t, events = t0, []
    for fr, dets in frames_and_dets:
        events += eng.update(fr, dets, t)
        t += dt
    return t, events


def opened(*hands):
    return [Det("box_open", 0.9, BOX)] + [Det("hand", 0.8, h) for h in hands]


def test_fill_ratio_separates_pack_from_empty_even_in_shadow():
    cells = slot_cells(BOX, 3)
    full, empty, shade = frame([True] * 3), frame([False] * 3), frame([False] * 3, SHADOW)
    assert all(fill_ratio(full, c) > 0.9 for c in cells)
    assert all(fill_ratio(empty, c) < 0.05 for c in cells)
    assert all(fill_ratio(shade, c) < 0.05 for c in cells)


def test_slots_follow_the_long_side_of_an_upright_box():
    cells = slot_cells((300, 50, 450, 500), 3)
    ys = [(c[1] + c[3]) / 2 for c in cells]
    assert ys == sorted(ys) and len(set(round(y) for y in ys)) == 3


def test_a_short_box_raises_one_alert_and_it_clears_when_filled(eng):
    t, ev = run(eng, [(frame([True] * 3), [Det("box_closed", 0.9, BOX)])] * 5, 0.0)
    assert [e.kind for e in ev] == ["box_in"]
    t, ev = run(eng, [(frame([True] * 3), opened())] * 10, t)       # opened, full
    assert eng.count() == 3 and "box_open" in [e.kind for e in ev] and "box_ok" in [e.kind for e in ev]
    # a hand takes the pack out of S2: S2 is hidden meanwhile, nothing is judged
    s2 = slot_outline(BOX, 3)[1]
    t, ev = run(eng, [(frame([True, False, True]), opened(s2))] * 15, t)
    assert not [e for e in ev if e.kind == "alert_short"]
    assert eng.slots[1].state == "filled"                             # not read while covered
    # hand gone: S2 reads empty, then after settle + alert_after the alert, once
    t, ev = run(eng, [(frame([True, False, True]), opened())] * 40, t)
    kinds = [e.kind for e in ev]
    assert kinds.count("pack_out") == 1 and kinds.count("alert_short") == 1
    alert = next(e for e in ev if e.kind == "alert_short")
    assert alert.severity == "high" and "S2" in alert.detail and "2/3" in alert.title
    assert eng.verdict(t) == "TIDAK KOMPLIT"
    # refilled: cleared with an event
    t, ev = run(eng, [(frame([True] * 3), opened())] * 25, t)
    assert "alert_clear" in [e.kind for e in ev] and eng.verdict(t) == "KOMPLIT"


def test_a_hand_holding_the_box_end_does_not_block_the_check(eng):
    end_panel = (BOX[2] - 60, BOX[1] - 40, BOX[2] + 80, BOX[3] + 60)   # over the right end panel only
    t, ev = run(eng, [(frame([True, True, False]), opened(end_panel))] * 40, 0.0)
    assert "alert_short" in [e.kind for e in ev]


def test_a_flicker_shorter_than_the_confirm_time_is_ignored(eng):
    t, _ = run(eng, [(frame([True] * 3), opened())] * 20, 0.0)
    t, ev = run(eng, [(frame([True, False, True]), opened())] * 2, t)  # 0.2 s of a bad reading
    t, ev2 = run(eng, [(frame([True] * 3), opened())] * 10, t)
    assert not [e for e in ev + ev2 if e.kind in ("pack_out", "alert_short")]


def test_box_leaving_closes_its_record_with_the_last_judged_count(eng):
    t, _ = run(eng, [(frame([True, False, False]), opened())] * 40, 0.0)
    t, ev = run(eng, [(frame([True] * 3), [])] * 20, t)                 # gone for 2 s
    short = [e for e in ev if e.kind == "box_short"]
    assert short and "1/3" in short[0].title
    rec = eng.history[0]
    assert rec.status == "TIDAK KOMPLIT" and rec.count == 1 and rec.empty == ["S2", "S3"]
    assert rec.action() == "Tahan, tambah 2 pack"
    assert eng.box is None


def test_closing_the_lid_after_the_check_closes_the_record(eng):
    t, _ = run(eng, [(frame([True] * 3), opened())] * 20, 0.0)
    t, ev = run(eng, [(frame([True] * 3), [Det("box_closed", 0.9, BOX)])] * 10, t)
    out = [e for e in ev if e.kind == "box_out"]
    assert out and eng.history[0].status == "KOMPLIT" and eng.history[0].end_reason == "ditutup"


def test_calibration_moves_the_threshold(tmp_path):
    st = SettingsStore(str(tmp_path))
    assert st.thresholds() == [0.45, 0.45, 0.45]
    st.save_calibration({"full": [0.8, 0.7, 0.9], "empty": [0.1, 0.05, 0.2]})
    assert st.thresholds() == pytest.approx([0.45, 0.375, 0.55])
    st2 = SettingsStore(str(tmp_path))                                   # kept on disk
    assert st2.thresholds() == pytest.approx([0.45, 0.375, 0.55])


def test_settings_reject_unknown_and_bad_values(tmp_path):
    st = SettingsStore(str(tmp_path))
    with pytest.raises(ValueError):
        st.update({"model_path": "/etc/passwd"})
    with pytest.raises(ValueError):
        st.update({"slots": 40})

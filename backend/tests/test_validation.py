"""Validation harness: metrics, OBD-II log parsing and alignment, KITTI loading and calibration, provenance."""

import json

import cv2
import numpy as np
import pytest

from crashlens.evaluation import kitti, metrics, obd, provenance
from crashlens.pipeline.reconstruct import apply_h, homography


# ---------------------------------------------------------------- metrics
def test_speed_errors_in_mph_and_percent():
    est = [10.0, 11.0, 0.5]
    tru = [10.0, 10.0, 1.0]  # last sample is below 2 m/s: counted in MAE, not in percentages
    r = metrics.speed_errors(est, tru)
    assert r["n"] == 3
    assert r["mae_mph"] == pytest.approx((0 + 1 + 0.5) / 3 * metrics.MPS_TO_MPH, abs=0.01)
    assert r["median_pct"] == pytest.approx(5.0)  # median of 0 % and 10 %


def test_summary_splits_by_condition_and_names_worst_clip():
    rows = [
        {"clip": "a", "conditions": {"light": "day"}, "mae_mph": 1.0, "median_pct": 3.0, "reason": ""},
        {"clip": "b", "conditions": {"light": "night"}, "mae_mph": 4.0, "median_pct": 12.0, "reason": "unlit road"},
    ]
    s = metrics.summarize(rows)
    assert s["overall"]["worst"]["clip"] == "b"
    assert s["overall"]["worst"]["reason"] == "unlit road"
    assert s["by_condition"]["light=night"]["clips"] == 1
    assert s["by_condition"]["surface=unknown"]["clips"] == 2
    md = metrics.markdown_table("t", {"git_sha": "abc", "created_at": "now", "command": "c", "machine": {}}, rows, s)
    assert "light=night" in md and "unlit road" in md


# ---------------------------------------------------------------- OBD-II
def test_obd_log_kmh_with_clock_times(tmp_path):
    p = tmp_path / "log.csv"
    p.write_text("Device Time,Speed (OBD)(km/h),RPM\n12:00:00.0,0,800\n12:00:01.0,36,1500\n12:00:02.0,72,2000\n")
    t, v = obd.load_log(p)
    assert t.tolist() == [0.0, 1.0, 2.0]
    assert v.tolist() == pytest.approx([0.0, 10.0, 20.0])


def test_obd_log_semicolons_mph_and_explicit_columns(tmp_path):
    p = tmp_path / "log.csv"
    p.write_text("seconds;vehicle speed mph\n5;10\n6;\n7;20\n")
    t, v = obd.load_log(p)
    assert t.tolist() == [0.0, 2.0]  # the empty row is dropped
    assert v.tolist() == pytest.approx([4.4704, 8.9408])


def test_obd_alignment_by_event_and_offset():
    log_t = np.array([0.0, 10.0, 20.0])
    # the car starts rolling at log t=10 and at video t=2
    assert obd.to_video_time(log_t, sync=(2.0, 10.0)).tolist() == [-8.0, 2.0, 12.0]
    assert obd.to_video_time(log_t, offset_s=5.0).tolist() == [-5.0, 5.0, 15.0]
    with pytest.raises(ValueError):
        obd.to_video_time(log_t)
    v = obd.speed_at(np.array([0.0, 1.0]), np.array([0.0, 10.0]), np.array([0.5, 2.0]))
    assert v[0] == pytest.approx(5.0) and np.isnan(v[1])


# ---------------------------------------------------------------- KITTI
P_TEST = np.array([[721.5, 0, 609.6, 44.9], [0, 721.5, 172.9, 0.2], [0, 0, 1, 0.003]])


def _fake_drive(root, n=25):
    date, name = "2011_09_26", "2011_09_26_drive_0001"
    d = root / date / f"{name}_sync"
    (d / "image_02" / "data").mkdir(parents=True)
    (d / "oxts" / "data").mkdir(parents=True)
    (root / date / "calib_cam_to_cam.txt").write_text(
        "calib_time: x\nS_rect_02: 1.242000e+03 3.750000e+02\nP_rect_02: " + " ".join(f"{x:e}" for x in P_TEST.ravel()) + "\n")
    stamps = []
    for i in range(n):
        cv2.imwrite(str(d / "image_02" / "data" / f"{i:010d}.png"), np.zeros((375, 1242, 3), np.uint8))
        vals = [0.0] * 30
        vals[kitti.OXTS_VF] = 8.0 + 0.1 * i
        (d / "oxts" / "data" / f"{i:010d}.txt").write_text(" ".join(map(str, vals)))
        stamps.append(f"2011-09-26 13:02:{25 + i // 10:02d}.{(i % 10) * 100000000:09d}")
    (d / "image_02" / "timestamps.txt").write_text("\n".join(stamps) + "\n")
    return name


def test_kitti_drive_loads_speed_time_and_projection(tmp_path):
    name = _fake_drive(tmp_path)
    drive = kitti.load_drive(tmp_path, name)
    assert len(drive.frames) == 25
    assert drive.speed[3] == pytest.approx(8.3)
    assert drive.t[10] == pytest.approx(1.0, abs=1e-6)
    assert drive.size == (1242, 375)
    assert np.allclose(drive.P, P_TEST)


def test_kitti_ground_points_are_a_consistent_calibration():
    pts = kitti.ground_points(P_TEST, cam_height=1.65, width_m=3.5, near=8.0, far=20.0)
    near_l, near_r, far_r, far_l = pts
    assert near_l[0] < near_r[0] and far_l[0] < far_r[0]  # left is left
    assert near_l[1] > far_l[1]  # near is lower in the image
    H = homography(pts, 3.5, 12.0)
    g, _ = apply_h(H, np.array(pts))
    assert np.allclose(g, [[0, 0], [3.5, 0], [3.5, 12.0], [0, 12.0]], atol=1e-6)


# ---------------------------------------------------------------- provenance
def test_machine_fingerprint_and_results_file(tmp_path, monkeypatch):
    m = provenance.machine()
    for k in ("chip", "cpu_cores_total", "ram_gb", "os", "python", "versions"):
        assert k in m
    assert provenance.machine_key(m) == provenance.machine_key(dict(m))
    monkeypatch.setattr(provenance, "RESULTS_DIR", tmp_path)
    path = provenance.write_results("x", {"git_sha": "abc1234", "dirty": True, "rows": []}, "# md\n")
    assert path.name == "x_abc1234-dirty.json"
    assert json.loads(path.read_text())["git_sha"] == "abc1234"
    assert path.with_suffix(".md").read_text() == "# md\n"


def test_perf_flags_are_recorded_and_tagged(monkeypatch):
    monkeypatch.setenv("CRASHLENS_FRAMES", "memory")
    monkeypatch.setenv("CRASHLENS_YOLO_BATCH", "8")
    flags = provenance.perf_flags()
    assert flags == {"CRASHLENS_FRAMES": "memory", "CRASHLENS_YOLO_BATCH": "8"}
    assert provenance.flags_tag(flags) == "frames-memory_yolo_batch-8"


# ---------------------------------------------------------------- benchmark preflight
def test_preflight_parsers_flag_battery_heat_and_busy_processes():
    from crashlens.evaluation import preflight as pf

    assert pf.parse_batt("Now drawing from 'AC Power'\n -InternalBattery-0 (id=1)\t87%; charging;") == ("AC Power", 87)
    assert pf.parse_therm("Note: No thermal warning level has been recorded\n") == []
    assert pf.parse_therm("Thermal warning level set to 2.\nCPU_Speed_Limit \t= 70\n") == [
        "thermal warning level 2", "CPU speed limited to 70 %"]
    top = pf.parse_ps(" 95.0 11 /Apps/Chrome Helper\n 3.0 12 /bin/zsh\n 50.0 99 python\n", skip_pids={99})
    assert top == [(95.0, 11, "Chrome Helper"), (3.0, 12, "zsh")]
    assert pf.parse_pressure("x thermalmonitord[1:2] mTPL = 1\ny thermalmonitord[1:2] mTPL = 2\n") == 2
    assert pf.parse_pressure("Timestamp Ty Process\n") is None
    assert pf.parse_free_pct("System-wide memory free percentage: 48%") == 48
    assert pf.parse_swap_used_mb("total = 2048.00M  used = 1299.62M  free = 748.38M") == 1299.62
    assert "WARNING" in pf.banner(["power: x"], ["not on AC power"]) and "clean" in pf.banner(["power: x"], [])

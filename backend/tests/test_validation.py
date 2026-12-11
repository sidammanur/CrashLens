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
        "calib_time: x\nS_rect_02: 1.242000e+03 3.750000e+02\nP_rect_02: "
        + " ".join(f"{x:e}" for x in P_TEST.ravel())
        + "\n"
    )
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
        "thermal warning level 2",
        "CPU speed limited to 70 %",
    ]
    top = pf.parse_ps(" 95.0 11 /Apps/Chrome Helper\n 3.0 12 /bin/zsh\n 50.0 99 python\n", skip_pids={99})
    assert top == [(95.0, 11, "Chrome Helper"), (3.0, 12, "zsh")]
    assert pf.parse_pressure("x thermalmonitord[1:2] mTPL = 1\ny thermalmonitord[1:2] mTPL = 2\n") == 2
    assert pf.parse_pressure("Timestamp Ty Process\n") is None
    assert pf.parse_free_pct("System-wide memory free percentage: 48%") == 48
    assert pf.parse_swap_used_mb("total = 2048.00M  used = 1299.62M  free = 748.38M") == 1299.62
    assert "WARNING" in pf.banner(["power: x"], ["not on AC power"]) and "clean" in pf.banner(["power: x"], [])


def test_bench_rr_flags_stalls_at_twice_the_median_and_reports_both_medians():
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    import bench

    def rnd(i, totals):  # one round of one config: per-clip totals
        runs = [{"clip": c, "total_s": t, "t0": 0, "t1": 0} for c, t in zip(bench.CLIPS, totals)]
        return {"round": i, "total_s": sum(totals), "clip_runs": runs}

    per = {
        "base": [rnd(0, [7, 7, 7]), rnd(1, [7, 7, 16]), rnd(2, [7, 7, 7.5])],  # 16 > 2 × 7.5: stall
        "fast": [rnd(0, [3, 3, 3]), rnd(1, [3, 3, 3]), rnd(2, [6, 3, 3])],
    }  # 6 = 2 × 3: not a stall (strictly >)
    bench.flag_stalls(per)
    assert [r["stalled"] for r in per["base"]] == [False, True, False]
    assert not any(r["stalled"] for r in per["fast"])
    x = {
        "label": "fast",
        "speedup_vs_baseline_median": 2.33,
        "speedup_range": [1.0, 3.22],
        "total_s_median": 9,
        "speedup_excl_stalled_median": 1.83,
        "speedup_excl_stalled_rounds": 2,
    }
    payload = {
        "baseline": "base",
        "rounds": 3,
        "clips": list(bench.CLIPS),
        "preflight": None,
        "machine": {"power": "AC Power"},
        "stalls": {"stalled": 1, "clip_runs": 18, "rate": 1 / 18},
        "summary": [{"label": "base", "total_s_median": 21}, x],
    }
    line = bench.headline(payload, "fast", Path("r.json"))
    assert "median 2.33x" in line and "stalls 1/18 clip runs (5.6 %)" in line
    assert "excl. stalled rounds: median 1.83x over 2 rounds" in line
    assert "power: AC Power" in line
    del payload["stalls"]  # results written before stall flagging still print
    assert "stalls" not in bench.headline(payload, "fast", Path("r.json"))


def test_procmon_per_second_cpu_excludes_own_tree_and_attributes_suspects_to_stalls():
    from datetime import datetime

    from crashlens.evaluation import procmon as pm

    assert pm.parse_cputime("0:01.50") == 1.5 and pm.parse_cputime("227:14.33") == 227 * 60 + 14.33
    assert pm.parse_cputime("1-00:00:02") == 86402
    prev = pm.parse_ps(
        "  10   1   0:01.00 /usr/sbin/mds_stores\n  20  10 0:00.00 x\n 99 1 0:05.00 python\n"
        " 100  99   0:00.00 /bin/child\n  30   1   0:00.50 old\n"
    )
    cur = pm.parse_ps(
        "  10   1   0:01.40 /usr/sbin/mds_stores\n 99 1 0:05.20 python\n 100 99 0:00.90 /bin/child\n"
        "  30   1   0:09.00 recycled\n  31   1   0:03.00 new\n"
    )
    top, own = pm.top_delta(prev, cur, 1.0, {99})
    assert top == [[40.0, 10, "mds_stores"]]  # recycled pid 30 and new pid 31 have no valid delta
    assert own == 110.0  # python + its child
    assert pm.suspect("mdworker_shared") == "Spotlight" and pm.suspect("mdworker-x") == "Spotlight"
    assert pm.suspect("bird") == "iCloud" and pm.suspect("zsh") is None
    assert pm.parse_lpm(" lowpowermode         1\n") == 1

    t = datetime(2026, 11, 23, 4, 14, 49, 756000).timestamp()
    levels = pm.parse_thermal_log(
        "Timestamp Ty Process\n"
        "2026-11-23 04:14:49.756 Df thermalmonitord[375:fd5] mTPL = 1\n"
        "2026-11-23 04:15:23.756 Df thermalmonitord[375:fd5] mTPL = 2\n"
    )
    assert levels == [(t, 1), (t + 34, 2)]
    assert pm.level_at(levels, t - 1) is None and pm.level_at(levels, t + 10) == 1

    def sample(ts, top):
        return {"t": ts, "lpm": 0, "own": 100.0, "top": top}

    samples = [
        sample(t + 20, [[60.0, 10, "mds_stores"], [30.0, 7, "Arc Helper"]]),
        sample(t + 21, [[2.0, 10, "mds_stores"]]),
        sample(t + 60, [[8.0, 5, "cloudd"]]),
    ]
    runs = [
        {"label": "stall", "t0": t + 10, "t1": t + 40, "stalled": True},
        {"label": "ok", "t0": t + 50, "t1": t + 70, "stalled": False},
    ]
    rep = pm.attribute(runs, samples, levels)
    s = rep["stalled_runs"][0]
    assert s["suspects_active"] == {"mds_stores": {"what": "Spotlight", "max_pct": 60.0, "seconds_active": 1}}
    assert (s["thermal_at_start"], s["thermal_max"], s["lpm"]) == (1, 2, [0])
    assert rep["suspects_in_clean_runs"] == {"cloudd": "1/1"} and rep["thermal_in_clean_runs_max"] == 2
    md = "\n".join(pm.markdown(rep))
    assert "mds_stores (Spotlight: 60 %, 1 s)" in md and "| 1 · 2 | off |" in md and "cloudd 1/1" in md
    assert "browser 0.3" in md and "Arc" not in md  # the user's apps are generalised in committed summaries
    for raw, safe in (
        ("RobloxPlayer", "game"),
        ("pycharm", "IDE"),
        ("Claude Helper (Renderer)", "AI assistant"),
        ("Browser Helper (Renderer)", "browser"),
        ("mds_stores", "mds_stores"),
        ("WindowServer", "WindowServer"),
        ("searchpartyd", "searchpartyd"),
        ("SomeApp", "other app"),
        ("zsh", "terminal"),
    ):
        assert pm.generalize(raw) == safe, raw


def test_require_ac_passes_on_ac_and_needs_a_typed_yes_otherwise():
    from crashlens.evaluation import preflight as pf

    said = []
    assert pf.require_ac("AC Power", ask=lambda _: "no", out=said.append) and not said
    assert pf.require_ac("Battery Power", ask=lambda _: "yes", out=said.append)
    assert "NOT ON AC POWER (power source: Battery Power)" in said[0]
    assert not pf.require_ac("Battery Power", ask=lambda _: "y", out=said.append)

    def eof(_):
        raise EOFError

    assert not pf.require_ac("Battery Power", ask=eof, out=said.append)


def test_eval_counts_wrong_driver_separately_from_abstaining():
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    import eval_samples as ev

    exp = "B (ran a red light, § 544.007)"
    fired_b = [{"rule_id": "red_light", "charges": "B"}]
    assert ev.verdict_outcome(exp, {"split": None, "fired_rules": []}) == "abstained"
    assert ev.verdict_outcome(exp, {"split": {"A": 0.2, "B": 0.8}, "fired_rules": fired_b}) == "correct"
    assert ev.verdict_outcome(exp, {"split": {"A": 0.7, "B": 0.3}, "fired_rules": []}) == "wrong_driver"
    assert ev.verdict_outcome(exp, {"split": {"A": 0.5, "B": 0.5}, "fired_rules": fired_b}) == "wrong_driver"
    assert ev.verdict_outcome(exp, {"split": {"A": 0.3, "B": 0.7}, "fired_rules": []}) == "right_driver_wrong_rule"
    c = ev.outcome_counts([{"outcome": "correct"}, {"outcome": "wrong_driver"}, {"outcome": None}])
    assert c["wrong_driver"] == 1 and c["no_result"] == 1 and c["wrong_driver_rate"] == 0.333


# ---------------------------------------------------------------- burned-in overlay OCR (parsing is engine-free)
def test_overlay_parsing_reads_speed_and_limit_and_rejects_ocr_slips():
    from crashlens.pipeline import overlay as ov

    B = ov.Box
    # text boxes Apple Vision returned on two frames of the bridge clip (text and coordinates only)
    f0 = [
        B("WHASI abe", 1, 337, 34, 266, 54),
        B("2024 03 01, 12:00:46 PM EST", 1, 778, 13, 167, 11),
        B("40", 1, 913, 37, 27, 18),
        B("mph", 1, 915, 58, 26, 10),
        B("LIMIT 35", 1, 909, 66, 35, 15),
    ]
    f48 = [B("35", 1, 914, 37, 28, 18), B("mph", 1, 916, 55, 26, 9), B("LIMIT 3E", 1, 909, 72, 34, 10)]
    assert ov.parse_speed(f0) == (40.0, "mph") and ov.parse_limit(f0) == 35
    assert ov.parse_speed(f48) == (35.0, "mph") and ov.parse_limit(f48) is None  # "3E" is rejected, not guessed
    overlap = [B("35", 1, 914.0, 37.2, 27.0, 18.1), B("mph", 1, 916.0, 55.0, 26.0, 9.0)]  # boxes overlap by 0.3 px
    assert ov.parse_speed(overlap) == (35.0, "mph")
    assert ov.parse_speed([B("64 km/h", 1, 10, 10, 60, 12)]) == (64 * ov.KMH_TO_MPH, "km/h")
    assert ov.parse_speed([B("40", 1, 0, 0, 20, 18), B("mph", 1, 0, 20, 20, 9), B("55 mph", 1, 300, 0, 60, 12)]) is None
    assert ov.parse_speed([B("12:00:46", 1, 0, 0, 60, 12), B("2024", 1, 0, 20, 40, 12)]) is None  # no unit, no speed
    assert ov.parse_speed([B("40", 0.3, 0, 0, 20, 18), B("mph", 0.3, 0, 20, 20, 9)]) is None  # low OCR confidence
    assert ov.parse_limit([B("SPEED LIMIT 33", 1, 0, 0, 90, 12)]) is None  # not a US limit (multiple of 5)
    assert ov.consensus_limit([35, None, 35, 35, None]) == (35, "3/5")
    assert ov.consensus_limit([35, 30, 35, None]) == (None, "2/4")


def test_overlay_check_flags_a_reconstruction_off_by_more_than_15_percent():
    import numpy as np

    from crashlens.pipeline import overlay as ov

    o = {"available": True, "samples": [{"t": t, "speed_mph": 40.0} for t in (0.0, 0.5, 1.0, 1.5, 2.0)]}
    t = np.linspace(0, 3, 31)
    assert ov.check(o, t, np.full(31, 40 / 2.23694), 2.5)["flagged"] is False
    c = ov.check(o, t, np.full(31, 25 / 2.23694), 2.5)
    assert c["flagged"] and c["disagreement"] == 0.375
    assert ov.check({"available": True, "samples": []}, t, np.zeros(31), 2.5) is None


def test_overlay_ocr_reads_a_rendered_overlay_when_the_engine_is_available():
    import cv2
    import numpy as np
    import pytest

    from crashlens.pipeline import overlay as ov

    if not ov.available():
        pytest.skip("Apple Vision OCR not available on this platform")
    img = np.full((360, 640, 3), 40, np.uint8)
    cv2.putText(img, "40", (560, 50), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (255, 255, 255), 2)
    cv2.putText(img, "mph", (562, 78), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
    cv2.putText(img, "LIMIT 35", (540, 110), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
    boxes = ov.recognize(img)
    assert ov.parse_speed(boxes) == (40.0, "mph") and ov.parse_limit(boxes) == 35


def test_overlay_scale_factor_is_bounded_and_needs_enough_readings():
    import numpy as np

    from crashlens.pipeline import overlay as ov

    o = {"available": True, "samples": [{"t": t, "speed_mph": 40.0} for t in (0.0, 0.5, 1.0, 1.5)]}
    t = np.linspace(0, 3, 31)
    k = ov.scale_factor(o, t, np.full(31, 22 / 2.23694), 2.5)
    assert k == pytest.approx(40 / 22, rel=1e-3)
    assert ov.scale_factor(o, t, np.full(31, 10 / 2.23694), 2.5) is None  # x4: outside 0.5-2, refuse
    assert ov.scale_factor({"available": True, "samples": o["samples"][:2]}, t, np.full(31, 9.8), 2.5) is None


def test_eval_overlay_compares_reconstructed_speed_with_the_readings_before_impact():
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    import eval_overlay

    scene = {"vehicles": [{"track": [{"t": t / 10, "speed": 20 / 2.23694} for t in range(40)]}]}
    ov = {
        "samples": [
            {"t": 0.5, "speed_mph": 25.0},
            {"t": 1.0, "speed_mph": 25.0},
            {"t": 1.5, "speed_mph": 25.0},
            {"t": 3.5, "speed_mph": 0.0},
        ]
    }  # the last one is after t_end
    c = eval_overlay.compare(scene, ov, 3.0)
    assert c["overlay_readings"] == 3 and c["mae_mph"] == 5.0 and c["median_pct"] == 20.0 and c["bias_mph"] == -5.0
    assert eval_overlay.compare(scene, {"samples": ov["samples"][:2]}, 3.0) is None


def test_overlay_check_uses_matching_windows():
    import numpy as np

    from crashlens.pipeline import overlay as ov

    # overlay 40 mph early, 35 mph in the last 2 s; reconstruction a steady 41 mph (the bridge clip's pattern)
    o = {
        "available": True,
        "samples": [{"t": t, "speed_mph": 40.0 if t < 3.0 else 35.0} for t in np.arange(0, 5.0, 0.5)],
    }
    t = np.linspace(0, 5.5, 56)
    c = ov.check(o, t, np.full(56, 41 / 2.23694), 5.0)
    assert c["near_impact"]["overlay_mph_median"] == 35.0 and c["near_impact"]["disagreement"] > 0.15
    assert c["flagged"]  # the whole-clip median alone (13 %) would hide it


def test_overlay_check_compares_only_where_the_own_speed_is_measured():
    import numpy as np

    from crashlens.pipeline import overlay as ov

    o = {"available": True, "samples": [{"t": t, "speed_mph": 35.0} for t in np.arange(0, 5.0, 0.5)]}
    t = np.linspace(0, 5.5, 56)
    sp = np.where(t < 3.0, 35.5, 60.0) / 2.23694  # after 3 s the own speed is assumed (and wildly off)
    usable = t < 3.0
    c = ov.check(o, t, sp, 5.0, usable=usable)
    assert c["readings"] == 6 and not c["flagged"]  # only readings at measured times; nothing assumed is "validated"


def test_overlay_check_says_when_too_little_own_speed_was_measured_to_compare():
    from crashlens.pipeline import run

    track = [{"t": i / 10, "speed": 15.0, "kind": "measured" if i < 10 else "assumed"} for i in range(60)]
    scene = {"vehicles": [{"track": track}], "impact": {"t": 5.5}}
    ov = {"available": True, "samples": [{"t": t / 2, "speed_mph": 35.0} for t in range(10)]}
    out = run.apply_overlay_check({"warnings": [], "confidence": 0.6}, scene, ov)
    assert out["overlay_check"]["compared"] is False and not out["overlay_check"]["flagged"]
    assert "2 of 10" in out["overlay_check"]["reason"]

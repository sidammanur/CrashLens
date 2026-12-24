# crashlens first: importing it sets the x86 CPU settings (crashlens/cpu.py) before any test module loads numpy or cv2
import pytest

from crashlens import store


@pytest.fixture(autouse=True)
def _tmp_data_dir(tmp_path, monkeypatch):
    """Every test gets its own data directory; nothing ever touches backend/data/."""
    data = tmp_path / "data"
    monkeypatch.setenv("CRASHLENS_DATA_DIR", str(data))
    monkeypatch.setattr(store, "DATA_DIR", data)  # store resolves this at import time
    monkeypatch.setenv("CRASHLENS_INCLUDE_FIXTURES", "1")  # engine/dispute tests use the fixture case
    return data


@pytest.fixture(autouse=True)
def _no_yolo(monkeypatch):
    """Unit tests never load the real detector: by default every frame has no detections."""
    from crashlens.pipeline import perception

    def empty_detector(paths):
        for _ in paths:
            yield []

    monkeypatch.setattr(perception, "DETECTOR", empty_detector)
    return empty_detector


WELL_CALIBRATED = {
    "source": {"pairs": "backend/data/eval_real/kitti_test_(fixture: a well-calibrated camera)", "mode": "fixture"},
    "bands": [
        {"range": r, "centre_m": c, "n": 0, "along_sd": 0.2, "along_bias_rms": 0.1, "along_total": 0.25,
         "lat_sd": 0.1, "lat_bias_rms": 0.05, "lat_total": 0.12}
        for r, c in (("0-10 m", 5.0), ("10-20 m", 15.0), ("20-40 m", 30.0), ("40+ m", 50.0))
    ],
    "rho_per_0.1s": 0.9,
    "ego_speed_rel_sd": 0.02, "ego_speed_rel_bias_rms": 0.01, "ego_speed_rel_total": 0.03,
    "other_speed_sd": 0.3, "other_speed_bias_rms": 0.1, "other_speed_total": 0.35,
}  # fmt: skip


@pytest.fixture
def well_calibrated(monkeypatch):
    """Rule-geometry tests: facts' sigmas from a well-calibrated camera instead of the measured KITTI-TEST model (the
    margins themselves are tested in test_error_model.py and with the real model in test_pipeline_r2.py)."""
    import numpy as np

    from crashlens.fault import error_model as em

    monkeypatch.setattr(em, "MODEL", WELL_CALIBRATED)
    monkeypatch.setattr(em, "_C", np.array([b["centre_m"] for b in WELL_CALIBRATED["bands"]]))
    monkeypatch.setattr(em, "LANE", WELL_READ_PAINT)
    monkeypatch.setitem(em.MODELS, "auto", WELL_CALIBRATED)
    monkeypatch.setitem(em.MODELS, "clicked", WELL_CALIBRATED)


WELL_READ_PAINT = {
    "source": {"dataset": "fixture: lane lines read well"},
    "bands": [{"range": r, "centre_m": c, "n": 200, "sd": 0.03, "bias_rms": 0.02, "total": 0.036, "outlier_rate": 0.0}
              for r, c in (("0-10 m", 5.0), ("10-20 m", 15.0), ("20-40 m", 30.0), ("40+ m", 50.0))],
    "rho_per_frame": 0.8,
}  # fmt: skip

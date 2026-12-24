"""No Ultralytics analytics event leaves this process, and the user's Ultralytics settings file is left alone."""

from types import SimpleNamespace

import pytest

pytest.importorskip("ultralytics")


def test_no_analytics_event_is_sent_and_settings_file_is_untouched(monkeypatch):
    from ultralytics.hub import utils as hub_utils
    from ultralytics.utils import SETTINGS

    from crashlens.pipeline.ultralytics_quiet import quiet_ultralytics

    saved, sent = [], []
    monkeypatch.setattr(type(SETTINGS), "_save", lambda self: saved.append(True))
    before = SETTINGS.file.read_bytes() if SETTINGS.file.is_file() else None
    monkeypatch.setattr(hub_utils, "smart_request", lambda *a, **k: sent.append((a, k)))
    monkeypatch.setattr(hub_utils.events, "enabled", True)  # as on a machine where analytics are on (the default)
    monkeypatch.setattr(hub_utils.events, "t", 0.0)  # past the rate limit: an enabled object would send now

    quiet_ultralytics()
    for mode in ("predict", "train", "val", "export"):
        hub_utils.events(SimpleNamespace(mode=mode, task="detect", model="yolo11s.pt", format="onnx"))

    assert sent == []  # nothing posted to Google Analytics
    assert hub_utils.events.enabled is False
    assert SETTINGS["sync"] is False  # in this process only
    assert saved == []  # the settings file was never written
    assert (SETTINGS.file.read_bytes() if SETTINGS.file.is_file() else None) == before


def test_the_detector_quiets_ultralytics_before_loading_a_model():
    import inspect

    from crashlens.pipeline import perception

    for fn in (perception.yolo_detector,):
        src = inspect.getsource(fn)
        assert src.index("quiet_ultralytics()") < src.index("YOLO(")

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

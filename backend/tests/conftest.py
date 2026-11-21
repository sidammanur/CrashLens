import pytest


@pytest.fixture(autouse=True)
def _tmp_data_dir(tmp_path, monkeypatch):
    """Every test gets its own DB directory; nothing ever touches backend/data/."""
    monkeypatch.setenv("CRASHLENS_DATA_DIR", str(tmp_path / "data"))
    return tmp_path / "data"

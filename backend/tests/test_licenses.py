"""make licenses-check (CI): the Credits & licenses data must match the dependency manifests."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "licenses.py"


def _load(tmp: Path):
    spec = importlib.util.spec_from_file_location("licenses_under_test", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    (tmp / "requirements.txt").write_text("fastapi==1.0.0\nnumpy==2.0.0  # maths\n# dev\npytest==8.0.0\n")
    (tmp / "package.json").write_text(json.dumps({"dependencies": {"react": "^19.0.0"}}))
    (tmp / "package-lock.json").write_text(json.dumps({"packages": {"node_modules/react": {"version": "19.1.0"}}}))
    mod.REQS, mod.PKG, mod.LOCK, mod.OUT = (
        tmp / n for n in ("requirements.txt", "package.json", "package-lock.json", "out.json")
    )
    return mod


def _write(mod, backend, frontend):
    mod.OUT.write_text(json.dumps({"backend": backend, "frontend": frontend}))


def test_check_passes_when_the_file_matches_the_manifests(tmp_path):
    mod = _load(tmp_path)
    _write(mod, [{"name": "fastapi", "version": "1.0.0"}, {"name": "numpy", "version": "2.0.0"}],
           [{"name": "react", "version": "19.1.0"}])  # fmt: skip
    assert mod.check() == 0


def test_check_fails_on_a_changed_version_a_new_dependency_or_a_missing_file(tmp_path):
    mod = _load(tmp_path)
    assert mod.check() == 1  # no file yet
    _write(mod, [{"name": "fastapi", "version": "0.9.0"}, {"name": "numpy", "version": "2.0.0"}],
           [{"name": "react", "version": "19.1.0"}])  # fmt: skip
    assert mod.check() == 1
    _write(mod, [{"name": "fastapi", "version": "1.0.0"}], [{"name": "react", "version": "19.1.0"}])
    assert mod.check() == 1


def test_dev_dependencies_are_not_runtime_dependencies(tmp_path):
    mod = _load(tmp_path)
    assert [d["name"] for d in mod.python_direct()] == ["fastapi", "numpy"]

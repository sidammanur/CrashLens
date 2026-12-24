"""The x86 CPU settings in crashlens/cpu.py are in force wherever the pipeline runs: they are set before cv2, numpy or
torch loads (any import of crashlens sets them), loading one of those first fails loudly, every script that uses
crashlens imports it first, and on ARM nothing is set."""

import ast
import os
import subprocess
import sys
from pathlib import Path

import pytest

from crashlens import cpu

BACKEND = Path(__file__).resolve().parents[1]
X86 = cpu.is_x86()
HEAVY = {"cv2", "numpy", "torch", "ultralytics", "scipy"}
CV_CPU_AVX2 = 11  # OpenCV's feature id (cvdef.h); the Python module has no constant for it


def _run(code: str) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items() if k not in cpu.PINNED}
    return subprocess.run([sys.executable, "-c", code], cwd=BACKEND, env=env, capture_output=True, text=True)


@pytest.mark.skipif(not X86, reason="x86 only: the settings pin x86 code paths")
def test_on_x86_this_process_runs_with_the_settings_and_opencv_has_avx2_off():
    import cv2

    assert cpu.unpinned() == {}
    assert not cv2.checkHardwareSupport(CV_CPU_AVX2)


@pytest.mark.skipif(not X86, reason="x86 only")
def test_on_x86_cv2_loaded_before_crashlens_fails():
    r = _run("import cv2\nimport crashlens")
    assert r.returncode != 0 and "Import crashlens first" in r.stderr


@pytest.mark.skipif(not X86, reason="x86 only")
def test_on_x86_crashlens_then_cv2_numpy_torch_load_pinned():
    r = _run(
        "import crashlens.pipeline.perception, cv2, torch\n"
        f"assert not cv2.checkHardwareSupport({CV_CPU_AVX2})\n"
        "assert torch.backends.cpu.get_cpu_capability() == 'AVX2', torch.backends.cpu.get_cpu_capability()"
    )
    assert r.returncode == 0, r.stderr[-2000:]


@pytest.mark.skipif(X86, reason="ARM only")
def test_on_arm_nothing_is_set():
    r = _run("import os, cv2\nfrom crashlens import cpu\nprint(sorted(k for k in cpu.PINNED if k in os.environ))")
    assert r.returncode == 0, r.stderr[-2000:]
    assert r.stdout.strip() == "[]"


def test_the_guard_refuses_a_library_loaded_without_the_settings(monkeypatch):
    monkeypatch.setattr(cpu, "is_x86", lambda machine=None: True)
    for k in cpu.PINNED:
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setitem(sys.modules, "cv2", sys.modules.get("cv2") or object())
    with pytest.raises(ImportError, match="Import crashlens first"):
        cpu.pin()


def test_the_guard_accepts_the_settings_set_beforehand(monkeypatch):
    monkeypatch.setattr(cpu, "is_x86", lambda machine=None: True)
    for k, v in cpu.PINNED.items():
        monkeypatch.setenv(k, v)
    monkeypatch.setitem(sys.modules, "numpy", sys.modules.get("numpy") or object())
    cpu.pin()


def _first(nodes, names: set[str]) -> int | None:
    lines = [
        n.lineno
        for n in nodes
        if isinstance(n, (ast.Import, ast.ImportFrom))
        for m in ([a.name for a in n.names] if isinstance(n, ast.Import) else [n.module or ""])
        if m.split(".")[0] in names
    ]
    return min(lines) if lines else None


def test_every_script_that_uses_crashlens_imports_it_before_numpy_or_cv2():
    late = []
    for p in sorted((BACKEND / "scripts").glob("*.py")):
        tree = ast.parse(p.read_text())
        uses = _first(ast.walk(tree), {"crashlens", "eval_samples"}) is not None  # also inside a function
        mine, heavy = _first(tree.body, {"crashlens", "eval_samples"}), _first(tree.body, HEAVY)
        if uses and heavy is not None and (mine is None or heavy < mine):
            late.append(p.name)
    assert late == []

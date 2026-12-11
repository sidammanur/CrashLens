"""Realistic replay renders: run Blender headless on a case's scene.json -> render.mp4 (+ render.json status).

Blender is found via $CRASHLENS_BLENDER, `blender` on PATH, or the standard macOS app location. Rendering runs in
a background thread (a few minutes); progress comes from Blender's frame log lines.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import threading
from pathlib import Path

from .pipeline.status import now_iso, write_json_atomic

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "blender" / "render_scene.py"
MAC_APP = Path("/Applications/Blender.app/Contents/MacOS/Blender")
# Blender <= 4 logs "Fra:12 Mem:..."; Blender 5 logs "... render | Video append frame 12".
FRAME_RE = re.compile(r"(?:Fra:\s*|append frame\s+)(\d+)", re.IGNORECASE)
_running: set[str] = set()
_guard = threading.Lock()


def blender_path() -> str | None:
    env = os.environ.get("CRASHLENS_BLENDER")
    if env and Path(env).is_file():
        return env
    found = shutil.which("blender")
    if found:
        return found
    return str(MAC_APP) if MAC_APP.is_file() else None


def read(case_dir: Path) -> dict:
    p = case_dir / "render.json"
    if p.is_file():
        return json.loads(p.read_text())
    return {"state": "none", "percent": 0.0, "message": "Not rendered yet", "view": None, "updated_at": None}


def _write(case_dir: Path, state: str, percent: float, message: str, view: str) -> None:
    write_json_atomic(
        case_dir / "render.json",
        {"state": state, "percent": round(percent, 1), "message": message, "view": view, "updated_at": now_iso()},
    )


def start(case_dir: Path, view: str = "chase") -> bool:
    """Start a render unless one is running for this case. Returns False if already running."""
    key = str(case_dir)
    with _guard:
        if key in _running:
            return False
        _running.add(key)
    _write(case_dir, "rendering", 0, "Starting Blender", view)
    threading.Thread(target=_run, args=(case_dir, view), daemon=True).start()
    return True


def _run(case_dir: Path, view: str) -> None:
    try:
        exe = blender_path()
        if exe is None:
            _write(case_dir, "failed", 0, "Blender is not installed on the server", view)
            return
        scene = json.loads((case_dir / "scene.json").read_text())
        total = max(2, round(scene["duration_s"] * 30) + 1)
        tmp = case_dir / "render.tmp.mp4"
        tmp.unlink(missing_ok=True)
        cmd = [
            exe,
            "-b",
            "--factory-startup",
            "--python",
            str(SCRIPT),
            "--",
            str(case_dir / "scene.json"),
            str(tmp),
            "--view",
            view,
            "--width",
            "1280",
            "--height",
            "720",
        ]
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        last = -1
        assert proc.stdout is not None
        for line in proc.stdout:
            m = FRAME_RE.search(line)
            if m:
                f = int(m.group(1))
                if f != last:
                    last = f
                    _write(case_dir, "rendering", 100 * f / total, f"Rendering frame {f} of {total}", view)
        code = proc.wait(timeout=1800)
        if code != 0 or not tmp.is_file() or tmp.stat().st_size == 0:
            _write(case_dir, "failed", 0, f"Blender exited with code {code}", view)
            return
        os.replace(tmp, case_dir / "render.mp4")
        _write(case_dir, "done", 100, "Render ready", view)
    except Exception as e:  # noqa: BLE001
        _write(case_dir, "failed", 0, f"Render failed: {e}", view)
    finally:
        with _guard:
            _running.discard(str(case_dir))

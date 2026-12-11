"""Where a number came from: git SHA, machine fingerprint, command line, time. Written into every results file."""

from __future__ import annotations

import json
import os
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
RESULTS_DIR = REPO / "results"


def _run(cmd: list[str]) -> str:
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=20, check=False).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def git_sha() -> tuple[str, bool]:
    """(short SHA, dirty?) of the repo's HEAD. Dirty means uncommitted changes to tracked files."""
    sha = _run(["git", "-C", str(REPO), "rev-parse", "--short", "HEAD"]) or "unknown"
    dirty = bool(_run(["git", "-C", str(REPO), "status", "--porcelain", "--untracked-files=no"]))
    return sha, dirty


def _sysctl(key: str) -> str:
    return _run(["sysctl", "-n", key])


def _version(mod: str) -> str | None:
    try:
        m = __import__(mod)
    except Exception:  # noqa: BLE001 - optional packages
        return None
    return getattr(m, "__version__", None)


def machine() -> dict:
    """Hardware and software identity. Two benchmark runs are comparable only if `machine_key` matches."""
    info: dict = {"os": platform.platform(), "arch": platform.machine(), "python": platform.python_version()}
    if sys.platform == "darwin":
        info["chip"] = _sysctl("machdep.cpu.brand_string")
        info["cpu_cores_total"] = int(_sysctl("hw.ncpu") or 0)
        p, e = _sysctl("hw.perflevel0.physicalcpu"), _sysctl("hw.perflevel1.physicalcpu")
        info["cpu_cores_performance"] = int(p) if p else None
        info["cpu_cores_efficiency"] = int(e) if e else None
        info["ram_gb"] = round(int(_sysctl("hw.memsize") or 0) / 2**30, 1)
        gpu = _run(["system_profiler", "SPDisplaysDataType"])
        cores = [ln.split(":")[1].strip() for ln in gpu.splitlines() if "Total Number of Cores" in ln]
        info["gpu_cores"] = int(cores[0]) if cores and cores[0].isdigit() else None
        info["os_version"] = _run(["sw_vers", "-productVersion"])
        batt = _run(["pmset", "-g", "batt"]).splitlines()
        info["power"] = batt[0].split("'")[1] if batt and "'" in batt[0] else None  # "AC Power" / "Battery Power"
    else:
        model = ""
        try:
            for ln in Path("/proc/cpuinfo").read_text().splitlines():
                if ln.startswith("model name"):
                    model = ln.split(":", 1)[1].strip()
                    break
            mem_kb = next(
                int(ln.split()[1]) for ln in Path("/proc/meminfo").read_text().splitlines() if ln.startswith("MemTotal")
            )
        except (OSError, StopIteration, ValueError):
            mem_kb = 0
        info.update(
            {
                "chip": model or platform.processor(),
                "cpu_cores_total": os.cpu_count(),
                "cpu_cores_performance": None,
                "cpu_cores_efficiency": None,
                "ram_gb": round(mem_kb / 2**20, 1),
                "gpu_cores": None,
            }
        )
    import cv2
    import numpy

    info["versions"] = {
        "numpy": numpy.__version__,
        "opencv": cv2.__version__,
        "torch": _version("torch"),
        "ultralytics": _version("ultralytics"),
        "coremltools": _version("coremltools"),
    }
    return info


def machine_key(m: dict) -> str:
    """The hardware part of the fingerprint (library versions are reported, not part of the identity)."""
    return "|".join(
        str(m.get(k))
        for k in (
            "chip",
            "cpu_cores_performance",
            "cpu_cores_efficiency",
            "cpu_cores_total",
            "gpu_cores",
            "ram_gb",
            "arch",
        )
    )


PERF_FLAGS = (
    "CRASHLENS_FRAMES",
    "CRASHLENS_DEVICE",
    "CRASHLENS_YOLO_BATCH",
    "CRASHLENS_COREML",
    "CRASHLENS_VEC_PROJ",
    "CRASHLENS_EGO_SCALE",
    "CRASHLENS_PIPELINE",
)


def perf_flags() -> dict[str, str]:
    """The performance switches set for this run (crashlens/perf.py); empty = original behaviour."""
    return {k: os.environ[k] for k in PERF_FLAGS if os.environ.get(k)}


def flags_tag(flags: dict[str, str]) -> str:
    return "_".join(f"{k.removeprefix('CRASHLENS_').lower()}-{v}" for k, v in sorted(flags.items()))


def header(command: str) -> dict:
    sha, dirty = git_sha()
    return {
        "git_sha": sha,
        "dirty": dirty,
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "command": command,
        "perf_flags": perf_flags(),
        "machine": machine(),
    }


def write_results(name: str, payload: dict, markdown: str | None = None) -> Path:
    """results/<name>_<sha>.json (+ .md). A dirty tree is marked in the file name so it can't pass as a commit."""
    RESULTS_DIR.mkdir(exist_ok=True)
    tag = payload["git_sha"] + ("-dirty" if payload.get("dirty") else "")
    path = RESULTS_DIR / f"{name}_{tag}.json"
    path.write_text(json.dumps(payload, indent=1, default=str) + "\n")
    if markdown is not None:
        path.with_suffix(".md").write_text(markdown)
    return path

"""One place for the x86 CPU settings that make the reconstruction repeatable across machines.

OpenCV, OpenBLAS (numpy), PyTorch and oneDNN each pick code paths for the CPU they run on (AVX2, AVX-512, FMA, ...).
Different paths round differently, and on the lane-change sample those rounding differences alone moved the tracks
about 2.5 m between two Linux machines with identical detections. Pinning every library to the same baseline makes
two x86 CPUs give the same result. It does not make the result more accurate, and ARM (Apple silicon) is left alone.

The libraries read these variables once, when they first load, so they have to be set before cv2, numpy or torch is
imported. `import crashlens` (any crashlens module) sets them; if one of those libraries was already imported with
other settings, the import fails instead of running with unpinned code paths.
"""

from __future__ import annotations

import os
import platform
import sys

PINNED = {
    "OPENCV_CPU_DISABLE": "AVX2,FP16,AVX512-SKX,AVX512-COMMON,AVX512_SKX,FMA3,AVX",
    "OPENBLAS_CORETYPE": "Haswell",
    "ATEN_CPU_CAPABILITY": "avx2",
    "ONEDNN_MAX_CPU_ISA": "AVX2",
}
WATCHED = ("cv2", "numpy", "torch")


def is_x86(machine: str | None = None) -> bool:
    return (machine or platform.machine()).lower() in {"x86_64", "amd64", "x86", "i386", "i686"}


def unpinned() -> dict[str, str | None]:
    """The pinned variables whose current value differs from the pinned one."""
    return {k: os.environ.get(k) for k, v in PINNED.items() if os.environ.get(k) != v}


def pin() -> None:
    if not is_x86():
        return
    loaded = [m for m in WATCHED if m in sys.modules]
    if loaded and unpinned():
        raise ImportError(
            f"{', '.join(loaded)} was imported before crashlens, so it loaded without the x86 CPU settings in "
            "crashlens/cpu.py and results would differ between machines. Import crashlens first."
        )
    os.environ.update(PINNED)

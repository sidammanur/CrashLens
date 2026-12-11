"""Own-speed integrator cost: the robust fit (robust_speed, commit 3821c52) vs the integrator before it (f94595f).

Same input for both: 207 steps at 30 fps (a 7 s clip), 13.4 m/s with 8 % noise and 27 % zero readings (the bridge
clip's line-scan). The old module is loaded from git, so this runs on any later commit.

  PYTHONPATH=. .venv/bin/python scripts/microbench/integrator.py
"""

import importlib.util
import platform
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

from crashlens.pipeline import reconstruct as new

OLD_REV = "f94595f"


def load_old():
    src = subprocess.run(
        ["git", "show", f"{OLD_REV}:backend/crashlens/pipeline/reconstruct.py"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    path = Path(tempfile.mkdtemp()) / "reconstruct_old.py"
    path.write_text(src)
    name = "crashlens.pipeline.reconstruct_old"
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod  # dataclasses look their module up here
    spec.loader.exec_module(mod)
    return mod


def steps(mod, n=207, fps=30, seed=0):
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(n):
        r = 13.4 * (1 + 0.08 * rng.standard_normal()) / fps
        if rng.random() < 0.27:
            r = 0.0
        out.append(mod.EgoStep(d=np.array([0.0, r]), dtheta=0.0, ok=True, inliers=50))
    return out


def main():
    print(f"{platform.machine()} macOS {platform.mac_ver()[0]} · python {platform.python_version()}")
    for name, mod in ((f"old ({OLD_REV})", load_old()), ("new (robust_speed)", new)):
        st = steps(mod)
        mod.integrate_ego(st, 30)  # warm-up
        ts = []
        for _ in range(30):
            t0 = time.perf_counter()
            mod.integrate_ego(st, 30)
            ts.append(time.perf_counter() - t0)
        print(
            f"{name}: median {np.median(ts) * 1000:.2f} ms, min {min(ts) * 1000:.2f} ms, max {max(ts) * 1000:.2f} ms "
            f"(30 calls, 207 steps)"
        )


if __name__ == "__main__":
    main()

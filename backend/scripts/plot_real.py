"""Plots for the real-world evaluation (make eval-real-plots).

  python scripts/plot_real.py --real results/real_kitti_<sha>.json [--fault results/fault_noise_<sha>.json]

Writes next to the inputs:
  real_kitti_<sha>_distance.png     median position error by range, oracle vs realistic calibration (clean video)
  real_kitti_<sha>_degradation.png  own-speed error and position error (10-20 m) per dashcam degradation
  fault_noise_<sha>_reliability.png share of correct / abstained / wrong-driver verdicts against the noise scale
Every plotted number is read from the results file; nothing is recomputed.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

# Categorical slots 1-4 of the validated default palette (dataviz skill, light mode); text stays in ink colours.
BLUE, ORANGE, AQUA, YELLOW = "#2a78d6", "#eb6834", "#1baf7a", "#eda100"
INK, MUTED, GRID, SURFACE = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"


def _style(ax) -> None:
    ax.set_facecolor(SURFACE)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(GRID)
    ax.tick_params(colors=MUTED, labelsize=9)
    ax.yaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def _bars(ax, labels, series: list[tuple[str, list, str]], ylabel: str) -> None:
    n = len(series)
    width = 0.8 / n
    for i, (name, vals, color) in enumerate(series):
        xs = [k + (i - (n - 1) / 2) * width for k in range(len(labels))]
        bars = ax.bar(xs, [v if v is not None else 0 for v in vals], width * 0.92, color=color, label=name)
        for b, v in zip(bars, vals):
            if v is not None:
                ax.annotate(f"{v:.1f}", (b.get_x() + b.get_width() / 2, b.get_height()), ha="center", va="bottom",
                            fontsize=8, color=INK, xytext=(0, 2), textcoords="offset points")  # fmt: skip
    ax.set_xticks(range(len(labels)), labels)
    ax.set_ylabel(ylabel, color=MUTED, fontsize=9)
    _style(ax)


def distance(real: dict, out: Path) -> None:
    s = real["summary"]
    keys = [k for k in ("clean/oracle", "clean/realistic") if k in s]
    ranges = [b["range"] for b in s[keys[0]]["position"]]
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.6), facecolor=SURFACE)
    for ax, field, title in (
        (axes[0], "long_median_m", "Along the road"),
        (axes[1], "lat_median_m", "Across the road"),
    ):
        series = [
            (k.split("/")[1], [b.get(field) for b in s[k]["position"]], BLUE if k.endswith("oracle") else ORANGE)
            for k in keys
        ]
        _bars(ax, ranges, series, "median |error| (m)")
        ax.set_title(title, color=INK, fontsize=10, loc="left")
    axes[0].legend(frameon=False, fontsize=9)
    title = "Other vehicles' position error by distance, KITTI tracking (clean video)"
    fig.suptitle(title, color=INK, fontsize=11, x=0.01, ha="left")
    fig.tight_layout()
    fig.savefig(out, dpi=150, facecolor=SURFACE)
    plt.close(fig)


def degradation(real: dict, out: Path) -> None:
    s = real["summary"]
    keys = [k for k in s if k.endswith("/realistic")]
    labels = [k.split("/")[0].replace("_", " ") for k in keys]
    ego = [s[k]["ego_speed"].get("mae_ms") for k in keys]
    pos = [next((b.get("long_median_m") for b in s[k]["position"] if b["range"] == "10-20 m"), None) for k in keys]
    fig, axes = plt.subplots(2, 1, figsize=(10, 5.6), facecolor=SURFACE)
    _bars(axes[0], labels, [("own speed", ego, BLUE)], "own-speed MAE (m/s)")
    axes[0].set_title("Own-speed error", color=INK, fontsize=10, loc="left")
    _bars(axes[1], labels, [("position", pos, ORANGE)], "median |error| at 10-20 m (m)")
    axes[1].set_title("Other vehicles' position error along the road, 10-20 m", color=INK, fontsize=10, loc="left")
    fig.suptitle(
        "Realistic calibration on degraded copies of KITTI tracking", color=INK, fontsize=11, x=0.01, ha="left"
    )
    fig.tight_layout()
    fig.savefig(out, dpi=150, facecolor=SURFACE)
    plt.close(fig)


def reliability(fault: dict, out: Path) -> None:
    rows = [r for r in fault["summary"] if r["model"] == "clean/realistic"] or fault["summary"]
    xs = [r["scale"] for r in rows]
    fig, ax = plt.subplots(figsize=(7, 3.8), facecolor=SURFACE)
    ends = []
    for key, name, color in (("correct_rate", "correct", BLUE), ("abstained_rate", "abstained", ORANGE),
                             ("wrong_driver_rate", "wrong driver", AQUA)):  # fmt: skip
        ys = [100 * r[key] for r in rows]
        ax.plot(xs, ys, color=color, linewidth=2, marker="o", markersize=5, label=name)
        ends.append([ys[-1], ys[-1], name])
    ends.sort(key=lambda e: e[0])  # direct labels at the line ends, pushed apart so equal values don't collide
    for i in range(1, len(ends)):
        ends[i][1] = max(ends[i][1], ends[i - 1][1] + 7)
    for y, label_y, name in ends:
        ax.annotate(f"{name} {y:.1f}%", (xs[-1], y), xytext=(8, (label_y - y) * 2.6), textcoords="offset points",
                    va="center", fontsize=9, color=INK)  # fmt: skip
    ax.set_xlabel("noise scale (1 = the error measured on KITTI, realistic calibration)", color=MUTED, fontsize=9)
    ax.set_ylabel("share of trials (%)", color=MUTED, fontsize=9)
    ax.set_ylim(-3, 103)
    ax.legend(frameon=False, fontsize=9)
    _style(ax)
    fig.suptitle("Verdicts on the rendered crashes with real-world measurement error injected", color=INK, fontsize=11,
                 x=0.01, ha="left")  # fmt: skip
    fig.tight_layout()
    fig.savefig(out, dpi=150, facecolor=SURFACE)
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--real", type=Path, required=True)
    ap.add_argument("--fault", type=Path)
    a = ap.parse_args()
    real = json.loads(a.real.read_text())
    stem = a.real.with_suffix("")
    distance(real, Path(f"{stem}_distance.png"))
    degradation(real, Path(f"{stem}_degradation.png"))
    if a.fault:
        reliability(json.loads(a.fault.read_text()), Path(f"{a.fault.with_suffix('')}_reliability.png"))
    print("wrote plots next to", a.real)


if __name__ == "__main__":
    main()

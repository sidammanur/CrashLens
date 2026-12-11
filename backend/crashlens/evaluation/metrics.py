"""Speed-error metrics and the results table (MAE in mph, median % error, worst clip with reason), split by
conditions."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

MPS_TO_MPH = 2.2369362921
MIN_TRUE_SPEED_MS = 2.0  # below ~4.5 mph a percentage error is meaningless (and the car may be stopped)
CONDITION_KEYS = ("light", "surface", "road")  # day/night, dry/wet, highway/city/...


def speed_errors(est_ms: Sequence[float], true_ms: Sequence[float]) -> dict:
    """Per-clip own-speed error over matched samples. Percentages use only samples with true speed above 2 m/s."""
    est, tru = np.asarray(est_ms, float), np.asarray(true_ms, float)
    ok = np.isfinite(est) & np.isfinite(tru)
    est, tru = est[ok], tru[ok]
    if len(est) == 0:
        return {"n": 0, "mae_mph": None, "median_pct": None, "max_abs_mph": None}
    err = np.abs(est - tru)
    moving = tru > MIN_TRUE_SPEED_MS
    pct = 100 * err[moving] / tru[moving]
    return {
        "n": int(len(est)),
        "mae_mph": round(float(err.mean()) * MPS_TO_MPH, 2),
        "median_pct": round(float(np.median(pct)), 1) if len(pct) else None,
        "max_abs_mph": round(float(err.max()) * MPS_TO_MPH, 2),
    }


def _summary(rows: list[dict]) -> dict:
    scored = [r for r in rows if r.get("mae_mph") is not None]
    if not scored:
        return {"clips": len(rows), "mae_mph": None, "median_pct": None, "worst": None}
    pcts = [r["median_pct"] for r in scored if r.get("median_pct") is not None]
    worst = max(scored, key=lambda r: (r.get("median_pct") or -1, r["mae_mph"]))
    return {
        "clips": len(rows),
        "mae_mph": round(float(np.mean([r["mae_mph"] for r in scored])), 2),
        "median_pct": round(float(np.median(pcts)), 1) if pcts else None,
        "worst": {
            "clip": worst["clip"],
            "median_pct": worst.get("median_pct"),
            "mae_mph": worst["mae_mph"],
            "reason": worst.get("reason") or "not recorded",
        },
    }


def summarize(rows: list[dict]) -> dict:
    """Overall summary plus one per value of each condition (e.g. light=day, light=night)."""
    out = {"overall": _summary(rows), "by_condition": {}}
    for key in CONDITION_KEYS:
        values = sorted({r.get("conditions", {}).get(key, "unknown") for r in rows})
        for v in values:
            sub = [r for r in rows if r.get("conditions", {}).get(key, "unknown") == v]
            out["by_condition"][f"{key}={v}"] = _summary(sub)
    return out


def _fmt(v, suffix: str = "") -> str:
    return "n/a" if v is None else f"{v}{suffix}"


def markdown_table(title: str, header: dict, rows: list[dict], summary: dict) -> str:
    m = header["machine"]
    lines = [
        f"# {title}",
        "",
        f"- git: `{header['git_sha']}`{' (dirty tree)' if header.get('dirty') else ''}",
        f"- run: {header['created_at']} · `{header['command']}`",
        f"- machine: {m.get('chip')} · {m.get('ram_gb')} GB · {m.get('os')}",
        "",
        "## Per clip",
        "",
        "| Clip | Conditions | Samples | MAE (mph) | Median error | Worst sample (mph) | Notes |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        cond = ", ".join(f"{k}={r.get('conditions', {}).get(k, 'unknown')}" for k in CONDITION_KEYS)
        lines.append(
            f"| {r['clip']} | {cond} | {r.get('n', 0)} | {_fmt(r.get('mae_mph'))} | "
            f"{_fmt(r.get('median_pct'), ' %')} | "
            f"{_fmt(r.get('max_abs_mph'))} | {r.get('reason') or ''} |"
        )
    lines += [
        "",
        "## Summary",
        "",
        "| Group | Clips | MAE (mph) | Median % error | Worst clip (why) |",
        "|---|---|---|---|---|",
    ]
    for name, s in [("all", summary["overall"]), *summary["by_condition"].items()]:
        w = s["worst"]
        worst = f"{w['clip']}: {_fmt(w['median_pct'], ' %')} ({w['reason']})" if w else "n/a"
        lines.append(f"| {name} | {s['clips']} | {_fmt(s['mae_mph'])} | {_fmt(s['median_pct'], ' %')} | {worst} |")
    return "\n".join(lines) + "\n"

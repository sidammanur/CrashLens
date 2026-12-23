"""Samples for the viewer: the one-line verdict caption, and the local-only real-footage samples.

Real samples are third-party clips we have no rights to distribute. They are listed from a config in the data folder
(<data>/local-samples/samples.json, gitignored with the rest of backend/data):
  {"samples": [{"slug": "...", "title": "...", "file": "<clip in local-samples/>", "case_id": "<analysed case>" | null,
                "waiting": "<why it isn't ready>"}]}
A sample is ready only when its case is analysed and the case's video is that clip (same SHA-256).
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from . import store


def _pct(x: float) -> int:
    return int(round(100 * x))


def caption(verdict: dict) -> str:
    """The verdict in one line, never more certain than it is: a wide or low-confidence split shows its range."""
    if verdict.get("status") != "ok" or not verdict.get("split"):
        return "Insufficient evidence"
    split = verdict["split"]
    who = "A" if split["A"] > split["B"] else "B"
    rng = (verdict.get("split_range") or {}).get(who)
    rules = [r for r in verdict.get("fired_rules", []) if r.get("charges") == who]
    why = ""
    if rules:
        statute = rules[0]["statute"]
        sec = statute[statute.index("§"):] if "§" in statute else statute
        why = f" · {rules[0]['title']} ({sec})"
    if rng and (verdict.get("confidence_level") == "low" or rng[1] - rng[0] > 0.2):
        return f"{who} · {_pct(rng[0])}–{_pct(rng[1])} %{why}"
    return f"{who} {_pct(split[who])} %{why}"


# Why a sample abstains, from the facts the code produced (the lane-change fact's causation note), in plain words.
_ENTRY_NOTES = {
    "already in the lane when first measured": "B already looked inside A's lane when first seen",
    "never fully inside the other car's lane": "B was never measured fully inside A's lane",
}


# Which rendered clip each site sample is made from (samples/<source>/): the left-turn sample is the demo clip, hit
# later in B's turn (scripts/scenarios.py left_turn_demo); samples/left-turn itself stays in the test set only.
SOURCES = {"left-turn": "demo/left-turn"}


def source(slug: str) -> str:
    return SOURCES.get(slug, slug)


def abstain_note(verdict: dict) -> str | None:
    """One plain line saying why a verdict abstained, derived from its facts; None when it didn't abstain."""
    if verdict.get("status") == "ok" and verdict.get("split"):
        return None
    for f in verdict.get("facts", []):
        note = (f.get("value") or {}).get("entry_note") if f.get("type") == "lane_change" else None
        for key, text in _ENTRY_NOTES.items():
            if note and note.startswith(key):
                return f"Abstains: {text}, so the cut-in couldn't be established."
    return "Abstains: no rule had enough measured evidence to apply."


def _sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def local_samples() -> dict:
    from . import verdicts

    d = store.DATA_DIR / "local-samples"
    cfg = d / "samples.json"
    if not cfg.is_file():
        return {"configured": False, "samples": []}
    out = []
    for e in json.loads(cfg.read_text()).get("samples", []):
        item = {"slug": e["slug"], "kind": "real", "title": e["title"], "case_id": e.get("case_id"), "ready": False,
                "reason": e.get("waiting") or "Not analysed yet"}
        cid, clip = e.get("case_id"), d / e.get("file", "")
        if cid and clip.is_file():
            try:
                meta = store.load_case(cid)
                status = json.loads((store.case_dir(cid) / "status.json").read_text())
            except (store.CaseNotFound, FileNotFoundError):
                item["reason"] = "Its case isn't in this data folder"
            else:
                if meta.evidence_sha256 != _sha(clip):
                    item["reason"] = "That case is of a different video"
                elif status.get("stage") != "done":
                    item["reason"] = "Its case isn't analysed yet"
                else:
                    scene = store.load_scene(cid)
                    v = verdicts.get_verdict(cid).model_dump()
                    item.update(ready=True, reason=None, caption=caption(v), impact_t=scene.impact.t,
                                duration_s=scene.duration_s, clip_offset_s=scene.clip_offset_s)
        out.append(item)
    return {"configured": True, "samples": out}

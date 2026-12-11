"""User-facing backend text (progress messages, reconstruction warnings, refusals and errors the app shows) uses
plain language: none of the banned terms in frontend/src/copy/banned-terms.json (tool names, fact IDs, snake_case
field names). Developer-only messages (server configuration, model export) are listed below and exempt."""

from __future__ import annotations

import ast
import json
import re
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
CONFIG = BACKEND.parent / "frontend" / "src" / "copy" / "banned-terms.json"

# Never shown in the app: server configuration, internal invariants, evaluation scripts.
DEV_ONLY_FILES = {"perf.py", "rules.py", "procmon.py", "provenance.py"}
DEV_ONLY_DIRS = {"evaluation"}
DEV_ONLY_TEXT = ("make coreml-export", "no measurements to smooth", "this H.264 encoder", "weight_formula")


def _text(n) -> str | None:
    if isinstance(n, ast.Constant) and isinstance(n.value, str):
        return n.value
    if isinstance(n, ast.JoinedStr):
        return "".join(v.value if isinstance(v, ast.Constant) else " " for v in n.values)
    if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Add):
        a, b = _text(n.left), _text(n.right)
        return None if a is None and b is None else (a or " ") + (b or " ")
    if isinstance(n, ast.IfExp):
        a, b = _text(n.body), _text(n.orelse)
        return None if a is None and b is None else (a or "") + " " + (b or "")
    return None


def user_strings() -> list[tuple[str, int, str]]:
    out = []
    for f in sorted((BACKEND / "crashlens").rglob("*.py")):
        if f.name in DEV_ONLY_FILES or DEV_ONLY_DIRS & set(f.parts):
            continue
        for n in ast.walk(ast.parse(f.read_text())):
            if not isinstance(n, ast.Call):
                continue
            fn = n.func
            name = fn.attr if isinstance(fn, ast.Attribute) else getattr(fn, "id", "")
            args: list = []
            if name == "write_status" and len(n.args) >= 4:
                args = [n.args[3]]
            elif name == "progress" and len(n.args) >= 2:
                args = [n.args[1]]
            elif name == "append" and "warn" in ast.unparse(fn.value):
                args = n.args[:1]
            elif name.endswith(("Error", "Exception", "Required", "Suspected", "Vehicle", "Invalid")):
                args = n.args[:1] + [k.value for k in n.keywords if k.arg in ("detail", "message")]
            for a in args:
                t = _text(a)
                if t and not any(d in t for d in DEV_ONLY_TEXT):
                    out.append((f"{f.relative_to(BACKEND)}:{n.lineno}", t))
    return out


def banned(text: str) -> list[str]:
    cfg = json.loads(CONFIG.read_text())
    hits = [t for t in cfg["terms"] if re.search(rf"(?<![A-Za-z]){re.escape(t)}(?![A-Za-z])", text, re.I)]
    hits += [name for name, rx in cfg["patterns"].items() if re.search(rx, text)]
    return hits


def test_the_scan_finds_the_user_facing_strings():
    texts = [t for _, t in user_strings()]
    assert len(texts) > 80
    assert any("tap the other vehicle" in t.lower() for t in texts)


def test_banned_patterns_work():
    assert banned("Detecting vehicles (YOLO11 + ByteTrack)") == ["YOLO", "ByteTrack"]
    assert banned("see F4 for details") == ["fact id"]
    assert banned("signal_state must be green") == ["snake_case field name"]
    assert banned("Finding vehicles") == []


def test_no_banned_terms_in_user_facing_backend_text():
    bad = [f"{where}: {text!r} -> {banned(text)}" for where, text in user_strings() if banned(text)]
    assert not bad, "\n".join(bad)


def test_frontend_rule_titles_match_the_rules_file():
    import yaml

    rules = yaml.safe_load((BACKEND / "crashlens" / "fault" / "rules.yaml").read_text())["rules"]
    src = (BACKEND.parent / "frontend" / "src" / "lib" / "plain.ts").read_text()
    block = src.split("export const RULE_TITLE", 1)[1].split("}", 1)[0]
    titles = dict(re.findall(r"(\w+): '([^']+)'", block))
    assert titles == {r["id"]: r["title"] for r in rules}

"""Case storage: each case is a directory of stage JSON files.

Sample cases ship in backend/fixtures/<case_id>/ and are read-only.
"""

from __future__ import annotations

import json
import logging
import os
import re
from pathlib import Path

from .schemas import CaseMeta, Fact, Scene

BACKEND_DIR = Path(__file__).resolve().parents[1]
FIXTURES_DIR = BACKEND_DIR / "fixtures"
DATA_DIR = Path(os.environ.get("CRASHLENS_DATA_DIR", BACKEND_DIR / "data"))

log = logging.getLogger(__name__)
_CASE_ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")


def _roots() -> tuple[Path, ...]:
    """Case roots in precedence order. Fixtures are test data: hidden unless explicitly enabled."""
    roots = [DATA_DIR / "cases"]
    if os.environ.get("CRASHLENS_INCLUDE_FIXTURES") == "1":
        roots.append(FIXTURES_DIR)
    return tuple(roots)


def valid_case_id(case_id: str) -> bool:
    return bool(_CASE_ID.match(case_id))


def case_dir(case_id: str) -> Path:
    return _case_dir(case_id)


class CaseNotFound(LookupError):
    pass


def _case_dir(case_id: str) -> Path:
    # Case IDs become path components: reject anything that could traverse.
    if not _CASE_ID.match(case_id):
        raise CaseNotFound(case_id)
    for root in _roots():
        d = root / case_id
        if (d / "case.json").is_file():
            return d
    raise CaseNotFound(case_id)


def _read(case_id: str, name: str):
    path = _case_dir(case_id) / name
    if not path.is_file():  # case exists but this stage hasn't produced output
        raise CaseNotFound(f"{case_id}/{name}")
    return json.loads(path.read_text())


def list_cases() -> list[CaseMeta]:
    # Same precedence as _case_dir: data overrides a fixture with the same id.
    found: dict[str, CaseMeta] = {}
    for root in reversed(_roots()):
        if root.is_dir():
            for d in sorted(root.iterdir()):
                if (d / "case.json").is_file():
                    try:
                        meta = CaseMeta.model_validate_json((d / "case.json").read_text())
                    except (ValueError, OSError) as e:  # one bad case must not break the list
                        log.warning("skipping unreadable case %s: %s", d.name, e)
                        continue
                    found[meta.case_id] = meta
    # Newest first (real cases); fixtures, when enabled, have older received_at.
    return sorted(found.values(), key=lambda m: m.received_at, reverse=True)


def load_case(case_id: str) -> CaseMeta:
    return CaseMeta.model_validate(_read(case_id, "case.json"))


def load_scene(case_id: str) -> Scene:
    return Scene.model_validate(_read(case_id, "scene.json"))


def load_facts(case_id: str) -> list[Fact]:
    return [Fact.model_validate(f) for f in _read(case_id, "facts.json")]

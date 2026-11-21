"""Rule definitions parsed from rules.yaml into immutable, validated structures."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

import yaml

RULES_PATH = Path(__file__).with_name("rules.yaml")
OPS = ("exists", "eq", "ne", "lt", "lte", "gt", "gte")


class RulesError(ValueError):
    pass


@dataclass(frozen=True)
class Condition:
    fact: str
    op: str
    operand: Any
    field: str | None = None
    actor: Literal["self", "other"] = "self"
    optional: bool = False


@dataclass(frozen=True)
class Group:
    kind: Literal["all", "any"]
    children: tuple[Node, ...]


Node = Condition | Group


@dataclass(frozen=True)
class Rule:
    id: str
    title: str
    statute: str
    statute_url: str
    primary: bool
    causation: float
    when: Node
    explain: str
    weight: float | None = None
    weight_formula: str | None = None
    unless_primary_fired: bool = False


def _parse_node(raw: dict[str, Any], where: str) -> Node:
    for kind in ("all", "any"):
        if kind in raw:
            items = raw[kind]
            if not isinstance(items, list) or not items:
                raise RulesError(f"{where}: '{kind}' needs a non-empty list")
            return Group(kind, tuple(_parse_node(c, where) for c in items))  # type: ignore[arg-type]
    ops = [o for o in OPS if o in raw]
    if "fact" not in raw or len(ops) != 1:
        raise RulesError(f"{where}: condition needs 'fact' and exactly one op of {OPS}: {raw}")
    actor = raw.get("actor", "self")
    if actor not in ("self", "other"):
        raise RulesError(f"{where}: actor must be 'other' (or omitted)")
    return Condition(
        fact=raw["fact"],
        op=ops[0],
        operand=raw[ops[0]],
        field=raw.get("field"),
        actor=actor,
        optional=bool(raw.get("optional", False)),
    )


def _parse_rule(raw: dict[str, Any]) -> Rule:
    rid = raw.get("id", "?")
    for key in ("id", "title", "statute", "statute_url", "primary", "causation", "when", "explain"):
        if key not in raw:
            raise RulesError(f"rule {rid}: missing '{key}'")
    if ("weight" in raw) == ("weight_formula" in raw):
        raise RulesError(f"rule {rid}: give exactly one of 'weight' or 'weight_formula'")
    return Rule(
        id=raw["id"],
        title=raw["title"],
        statute=raw["statute"],
        statute_url=raw["statute_url"],
        primary=bool(raw["primary"]),
        causation=float(raw["causation"]),
        when=_parse_node(raw["when"], f"rule {rid}"),
        explain=raw["explain"],
        weight=float(raw["weight"]) if "weight" in raw else None,
        weight_formula=raw.get("weight_formula"),
        unless_primary_fired=bool(raw.get("unless_primary_fired", False)),
    )


def load_rules(path: Path = RULES_PATH) -> tuple[Rule, ...]:
    doc = yaml.safe_load(path.read_text())
    rules = tuple(_parse_rule(r) for r in doc["rules"])
    if len({r.id for r in rules}) != len(rules):
        raise RulesError("duplicate rule ids")
    return rules

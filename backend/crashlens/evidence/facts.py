"""Annotated evidence -> facts, conflicts and corroborations. Pure: no I/O.

Each fact carries its source (police_report / photo / witness), a confidence by source, a label saying it was not
measured from video, and the evidence item it came from. Evidence fills what the video can't measure; where it
disagrees with a measured fact it is a conflict, shown with both values, and the video's value stays (the user can
dispute it with that evidence through the dispute flow).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from ..fault import engine
from ..fault.rules import Rule
from ..pipeline import facts as video_facts
from ..schemas import Actor, CaseMeta, Fact
from . import cr3

# Confidence by source (starting values the user gave): an officer's finding, a citation (labelled: a citation is not
# a civil fault finding), a photo annotation, a witness, the user's own word.
CONF_OFFICER = 0.75
CONF_CITATION = 0.8
CONF_PHOTO = 0.7
CONF_WITNESS = 0.6
CONF_USER = 0.3
MAY_HAVE_FACTOR = 0.5  # assumption: "may have contributed" is half as strong as "contributing"

# Damage zone on the car diagram -> the sides of the footprint it touches (the video's contact is one side).
ZONE_SIDES = {
    "front_left": {"front", "left_side"},
    "front": {"front"},
    "front_right": {"front", "right_side"},
    "right_side": {"right_side"},
    "rear_right": {"rear", "right_side"},
    "rear": {"rear"},
    "rear_left": {"rear", "left_side"},
    "left_side": {"left_side"},
}
WITNESS_RULE = {
    "ran_red_light": "red_light",
    "ran_stop_sign": "stop_sign",
    "speeding": "unsafe_speed",
    "crossed_centre_line": "left_of_center",
    "followed_too_closely": "follow_too_close",
}
STATUTE_RE = re.compile(r"\b(54[45]\.\d{3})\b")


@dataclass
class EvidenceFacts:
    facts: list[Fact] = field(default_factory=list)
    conflicts: list[dict[str, Any]] = field(default_factory=list)
    corroborations: list[dict[str, Any]] = field(default_factory=list)
    surface: tuple[str, str] | None = None  # (dry | wet, evidence id) for the stopping-distance friction


def _label(source: str) -> str:
    return engine.EVIDENCE_LABEL[source]


def _fact(item: dict, n: int, actor: Actor, ftype: str, value: dict, conf: float, source: str, t: float = 0.0) -> Fact:
    return Fact(
        id=f"{item['id']}.{n}",
        actor=actor,
        type=ftype,
        t=t,
        value=value,
        confidence=conf,
        source=source,
        evidence={
            "evidence_id": item["id"],
            "sha256": item.get("sha256"),
            "label": _label(source),
            "method": f"{_label(source)} (evidence {item['id']})",
        },
    )


def _find(facts: list[Fact], ftype: str, actor: Actor) -> Fact | None:
    return next((f for f in facts if f.type == ftype and f.actor == actor and f.source == "video"), None)


def build(items: list[dict], video: list[Fact], rules: list[Rule], meta: CaseMeta, scene: dict | None) -> EvidenceFacts:
    """Facts from every annotated item, and how they stand against the video facts."""
    out = EvidenceFacts()
    tr = video_facts.Tracks(scene) if scene else None
    t_imp = float(scene["impact"]["t"]) if scene else 0.0
    for item in items:
        ann = item.get("annotation")
        if not ann:
            continue
        n = 0

        def add(actor: Actor, ftype: str, value: dict, conf: float, source: str) -> Fact:
            nonlocal n
            n += 1
            f = _fact(item, n, actor, ftype, value, conf, source, t_imp)
            out.facts.append(f)
            return f

        if item["kind"] == "photo":
            for tag in ann["tags"]:
                if tag["tag"] == "damage":
                    _damage(out, item, tag, video, add)
                elif tag["tag"] == "sign":
                    _sign(out, item, tag, video, tr, add)
                else:
                    _road(out, item, tag["condition"], "photo", meta, add)
        elif item["kind"] == "police_report":
            unit_vehicle = {u["unit"]: u.get("vehicle") for u in ann["units"]}
            for u in ann["units"]:
                v = u.get("vehicle")
                if not v:
                    continue
                for codes, conf, kind in (
                    (u.get("contributing") or [], CONF_OFFICER, "officer_factor"),
                    (u.get("may_have_contributed") or [], CONF_OFFICER * MAY_HAVE_FACTOR, "officer_may_have"),
                ):
                    for code in codes:
                        rule = cr3.FACTOR_RULE.get(code)
                        if rule:
                            add(
                                v,
                                "finding",
                                {
                                    "rule_id": rule,
                                    "code": code,
                                    "kind": kind,
                                    "unit": u["unit"],
                                    "detail": "officer's "
                                    f"{'contributing' if kind == 'officer_factor' else 'may have contributed'} "
                                    f"factor {code} for unit {u['unit']}: {cr3.FACTORS[code]}",
                                },
                                conf,
                                "police_report",
                            )
            for c in ann.get("charges") or []:
                v = unit_vehicle.get(c["unit"])
                for statute in dict.fromkeys(STATUTE_RE.findall(c["charge"])):
                    rule = cr3.STATUTE_RULE.get(statute)
                    if v and rule:
                        add(
                            v,
                            "finding",
                            {
                                "rule_id": rule,
                                "statute": statute,
                                "kind": "citation",
                                "unit": c["unit"],
                                "detail": f"unit {c['unit']} cited: {c['charge']}",
                            },
                            CONF_CITATION,
                            "police_report",
                        )
            surf = ann.get("surface")
            if surf in cr3.SURFACE_FRICTION:
                _road(out, item, cr3.SURFACE_FRICTION[surf], "police_report", meta, add, label=cr3.SURFACE[surf])
        elif item["kind"] == "witness":
            for o in ann.get("observations") or []:
                rule = WITNESS_RULE.get(o["action"])
                if rule:
                    add(
                        o["vehicle"],
                        "finding",
                        {
                            "rule_id": rule,
                            "kind": "witness",
                            "detail": f"witness: {o['vehicle']} "
                            f"{o['action'].replace('_', ' ')}" + (f" ({o['detail']})" if o.get("detail") else ""),
                        },
                        CONF_WITNESS,
                        "witness",
                    )
                elif o["action"] in ("had_red", "had_green"):
                    _signal(out, item, o["vehicle"], "red" if o["action"] == "had_red" else "green", video, add)
                elif o["action"] == "turned_left":
                    vf = _find(video, "turning_left", o["vehicle"])
                    rec = {
                        "fact_type": "turning_left",
                        "driver": o["vehicle"],
                        "evidence_id": item["id"],
                        "source": "witness",
                    }
                    if vf is not None:
                        out.corroborations.append(rec)
                    elif any(f.actor == o["vehicle"] for f in video):
                        out.conflicts.append(
                            {
                                **rec,
                                "evidence_value": f"witness: {o['vehicle']} turned left",
                                "video_value": f"no left turn measured for {o['vehicle']}",
                            }
                        )
    _classify_findings(out, video, rules)
    return out


def _damage(out: EvidenceFacts, item: dict, tag: dict, video: list[Fact], add) -> None:
    v, zone = tag["vehicle"], tag["zone"]
    add(v, "contact_point", {"zone": zone}, CONF_PHOTO, "photo")
    imp = next((f for f in video if f.type == "impact"), None)
    contact = (imp.value.get("contact") or {}).get(v) if imp else None
    if contact is None:
        return
    rec = {"fact_type": "contact_point", "driver": v, "evidence_id": item["id"], "source": "photo"}
    if contact in ZONE_SIDES[zone]:
        out.corroborations.append(rec)
    else:
        out.conflicts.append({**rec, "evidence_value": zone, "video_value": contact, "video_fact": imp.id})


def _sign(out: EvidenceFacts, item: dict, tag: dict, video: list[Fact], tr, add) -> None:
    v = tag["governs"]
    if tag["sign"] != "speed_limit":
        add(v, "traffic_control", {"control": tag["sign"]}, CONF_PHOTO, "photo")
        return
    limit = float(tag["speed_mph"])
    measured = _find(video, "speed_over_limit", v)
    rec = {"fact_type": "speed_over_limit", "driver": v, "evidence_id": item["id"], "source": "photo"}
    if measured is not None:  # the video (user or overlay) already has a limit: compare, never replace
        if abs(float(measured.value["limit_mph"]) - limit) < 0.5:
            out.corroborations.append(rec)
        else:
            out.conflicts.append(
                {
                    **rec,
                    "evidence_value": f"posted limit {limit:.0f} mph",
                    "video_value": f"limit {measured.value['limit_mph']:.0f} mph "
                    f"({measured.value.get('limit_source')})",
                    "video_fact": measured.id,
                }
            )
        return
    if tr is None:
        add(v, "posted_limit", {"limit_mph": limit}, CONF_PHOTO, "photo")
        return
    _, _, mph = video_facts.pre_impact_speed_mph(tr, v)
    if mph is None:
        add(v, "posted_limit", {"limit_mph": limit}, CONF_PHOTO, "photo")
        return
    add(
        v,
        "speed_over_limit",
        {
            "speed_mph": round(mph, 1),
            "limit_mph": limit,
            "over_mph": round(mph - limit, 1),
            "limit_source": f"posted limit sign in photo {item['id']}",
        },
        CONF_PHOTO,
        "photo",
    )


def _road(
    out: EvidenceFacts, item: dict, condition: str, source: str, meta: CaseMeta, add, label: str | None = None
) -> None:
    conf = CONF_PHOTO if source == "photo" else CONF_OFFICER
    add("A", "road_condition", {"condition": condition, **({"as_reported": label} if label else {})}, conf, source)
    if condition not in ("wet", "dry"):
        return
    rec = {"fact_type": "road_condition", "driver": "A", "evidence_id": item["id"], "source": source}
    if meta.surface is None:
        if out.surface is None:
            out.surface = (condition, item["id"])
    elif meta.surface == condition:
        out.corroborations.append(rec)
    else:
        out.conflicts.append(
            {**rec, "evidence_value": condition, "video_value": f"{meta.surface} (entered by the user)"}
        )


def _signal(out: EvidenceFacts, item: dict, v: Actor, state: str, video: list[Fact], add) -> None:
    measured = _find(video, "signal_state_at_entry", v)
    rec = {"fact_type": "signal_state_at_entry", "driver": v, "evidence_id": item["id"], "source": "witness"}
    if measured is None:  # the light wasn't readable in the video: the witness fills it
        add(v, "signal_state_at_entry", {"signal_state": state}, CONF_WITNESS, "witness")
    elif measured.value.get("signal_state") == state:
        out.corroborations.append(rec)
    else:
        out.conflicts.append(
            {
                **rec,
                "evidence_value": state,
                "video_value": measured.value.get("signal_state"),
                "video_fact": measured.id,
            }
        )


def _classify_findings(out: EvidenceFacts, video: list[Fact], rules: list[Rule]) -> None:
    """Each finding against the video: it agrees (the rule holds on video facts), it fills a gap (the video can't
    judge it: the engine fires the rule from the finding, labelled), or it conflicts (the video judged it false)."""
    by_id = {r.id: r for r in rules}
    facts = list(video) + [f for f in out.facts if f.type != "finding"]
    for f in out.facts:
        if f.type != "finding" or f.value["rule_id"] not in by_id:
            continue
        rule, d = by_id[f.value["rule_id"]], f.actor
        verdict = engine.judge(rule.when, facts, d)
        rec = {
            "fact_type": "finding",
            "rule_id": rule.id,
            "driver": d,
            "evidence_id": f.evidence["evidence_id"],
            "source": f.source,
            "fact_id": f.id,
        }
        if verdict == "pass":
            out.corroborations.append(rec)
        elif verdict == "false":
            _, reasons = engine._explain_node(rule.when, facts, d)
            other = engine.other_of(d)
            hint = ""
            if engine.judge(rule.when, facts, other) == "pass":
                hint = (
                    f"The video shows this for {other}, not {d}: check which unit (or vehicle) the "
                    f"{'report' if f.source == 'police_report' else 'statement'} means."
                )
            out.conflicts.append(
                {
                    **rec,
                    "evidence_value": f.value["detail"],
                    "video_value": "; ".join(r for r in reasons if r.startswith(("false:", "missing:")))
                    or "the video's facts",
                    "hint": hint,
                }
            )

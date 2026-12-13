"""Vehicle types (crashlens/vehicle_types.yaml): one config drives dimensions, geometry and physics. How a type is drawn
(its 3D model) is presentation, kept in the frontend (frontend/src/config/vehicleModels.ts)."""

import math
import re
from pathlib import Path

import pytest

from crashlens import vehicles as V
from crashlens.pipeline import reconstruct as R

ALL = ["compact_sedan", "suv", "pickup", "van", "box_truck", "semi_tractor", "semi_trailer", "bus", "motorcycle"]


def test_the_config_lists_every_type_with_every_parameter():
    assert list(V.TYPES) == ALL
    for tid, t in V.TYPES.items():
        assert t.label
        assert 0 < t.width_m < t.length_m and 0 < t.height_m
        lo, hi, typ = t.camera_height_m
        assert 0 < lo < typ < hi
        dlo, dhi, dtyp = t.brake_decel_g
        assert 0 < dlo <= dtyp <= dhi < 1.2
        assert t.detector_classes, tid


FRONTEND_MODELS = Path(__file__).resolve().parents[2] / "frontend" / "src" / "config" / "vehicleModels.ts"


def test_every_vehicle_type_has_a_frontend_model_mapping():
    """Adding a type to vehicle_types.yaml without saying how the replay draws it fails here."""
    src = FRONTEND_MODELS.read_text()
    body = src[src.index("VEHICLE_MODELS") :]
    body = body[: body.index("}")]
    mapped = set(re.findall(r"^\s*([a-z_]+)\s*:", body, re.M))
    assert set(V.TYPES) <= mapped, f"no frontend model for: {sorted(set(V.TYPES) - mapped)}"
    assert mapped <= set(V.TYPES), f"frontend models for unknown types: {sorted(mapped - set(V.TYPES))}"


def test_the_backend_config_carries_no_presentation():
    import yaml

    raw = yaml.safe_load(V.CONFIG.read_text())
    assert all("model" not in v for v in raw.values())
    assert all("model" not in t for t in V.public())


@pytest.mark.parametrize(
    "tid,length,width,height",
    [
        ("compact_sedan", 4.5, 1.8, 1.45),
        ("suv", 4.8, 1.9, 1.75),
        ("pickup", 5.8, 2.0, 1.9),
        ("van", 5.1, 2.0, 1.9),
        ("box_truck", 7.5, 2.59, 3.5),
        ("semi_tractor", 6.5, 2.59, 4.0),
        ("semi_trailer", 21.0, 2.59, 4.1),
        ("bus", 12.2, 2.59, 3.2),
        ("motorcycle", 2.2, 0.8, 1.2),
    ],
)
def test_dimensions_and_ground_contact_offset_per_type(tid, length, width, height):
    t = V.get(tid)
    assert (t.length_m, t.width_m, t.height_m) == (length, width, height)
    assert t.contact_to_centre_m == pytest.approx(length / 2)  # stated assumption: box bottom = nearest end face
    assert V.size(tid) == (length, width)


def test_heavy_vehicles_brake_less_hard_and_only_the_semi_with_trailer_is_articulated():
    car = V.get("compact_sedan").brake_decel_g[2]
    for tid in ("box_truck", "semi_tractor", "semi_trailer", "bus"):
        assert V.get(tid).brake_decel_g[2] < car
    assert [t for t in ALL if V.get(t).articulated] == ["semi_trailer"]


def test_legacy_ids_from_saved_cases_still_resolve():
    assert V.normalize("car") == "compact_sedan"
    assert V.normalize("suv_pickup") == "suv"
    assert V.normalize("semi") == "semi_trailer"
    assert V.normalize("box_truck") == "box_truck"
    assert V.normalize("pickup") == "pickup"
    assert V.normalize("truck") == "pickup"  # old scene type for the YOLO class "truck": the 5.8 x 2.0 size it had
    assert V.normalize(None) == "compact_sedan"
    with pytest.raises(KeyError):
        V.normalize("tank")


def test_camera_height_prior_rejects_a_car_at_4_m_but_accepts_a_semi():
    assert not V.camera_height_plausible("compact_sedan", 4.0)
    assert V.camera_height_plausible("semi_trailer", 4.0)
    assert V.camera_height_plausible("box_truck", 4.0)
    assert V.camera_height_plausible("compact_sedan", 1.3)


W, H_PX, HFOV = 1280, 720, 110.0


def _cam_at(cam_h: float, vehicle: str):
    f = (W / 2) / math.tan(math.radians(HFOV) / 2)

    def project(x, y):
        return W / 2 + f * x / (y + 5.0), H_PX / 2 + f * cam_h / (y + 5.0)

    corners = [(0, 0), (3.66, 0), (3.66, 12.19), (0, 12.19)]
    H = R.homography([project(x, y) for x, y in corners], 3.66, 12.19)
    return R.solve_camera(H, W, H_PX, height_range=V.camera_height_range(vehicle), vehicle=vehicle)


def test_the_pipeline_applies_the_prior_to_a_cab_camera_at_3_95_m():
    semi = _cam_at(3.95, "semi_trailer")
    assert semi.focal_source == "homography" and abs(semi.cam_height - 3.95) < 0.05
    assert not any("implausible" in w for w in semi.warnings)
    car = _cam_at(3.95, "compact_sedan")
    assert car.focal_source != "homography" or any("implausible" in w for w in car.warnings)


# ---------------------------------------------------------------- B's type: suggested from the detector, overridable
@pytest.mark.parametrize(
    "cls,height,expected",
    [
        ("motorcycle", None, "motorcycle"),
        ("bus", None, "bus"),
        ("car", None, "compact_sedan"),
        ("truck", None, "pickup"),  # class only: the sizes these classes always had
        ("car", 1.45, "compact_sedan"),
        ("car", 1.78, "suv"),
        ("car", 1.95, "van"),
        ("truck", 1.9, "pickup"),
        ("truck", 3.4, "box_truck"),
        ("truck", 4.05, "semi_trailer"),
    ],
)
def test_b_type_is_suggested_from_its_class_and_measured_height(cls, height, expected):
    tid, why = V.suggest(cls, height_m=height)
    assert tid == expected and cls in why


def test_box_aspect_ratio_alone_separates_a_box_truck_from_a_car():
    # rear view: height / width. A box truck's box is taller than wide, a car's wider than tall
    assert V.suggest("truck", aspect=3.5 / 2.59)[0] == "box_truck"
    assert V.suggest("car", aspect=1.45 / 1.8)[0] == "compact_sedan"
    assert V.suggest("truck", aspect=1.9 / 2.0)[0] == "pickup"
    # a measured height wins over the aspect ratio (a side view's aspect says little)
    assert V.suggest("truck", aspect=0.3, height_m=3.4)[0] == "box_truck"


def test_an_unknown_class_falls_back_to_the_default_type():
    assert V.suggest("person")[0] == V.DEFAULT


# ---------------------------------------------------------------- statutes: nothing type-specific invented
def test_type_specific_statute_text_is_saved_verbatim_and_no_rule_depends_on_vehicle_type():
    import hashlib
    from pathlib import Path

    from crashlens.fault.rules import load_rules

    text = (Path(V.__file__).parent / "fault" / "statutes" / "tx_transp_vehicle_types.md").read_text()
    pinned = {  # SHA-256 of each section as rendered by statutes.capitol.texas.gov on 2026-12-10
        "545.062": "15802ab253ed14dce25eaa44597b078fb74b30599966a24af5219ef01277a949",
        "545.352": "e8f3c96eec19db12779d4f3ee95e359213e29b6bf00bbf284babf44eabb508c1",
    }
    for sec, h in pinned.items():
        i = text.index(f"Sec. {sec}.")
        j = text.find("\n\n---\n\n", i)
        assert hashlib.sha256((text[i:] if j < 0 else text[i:j]).rstrip().encode()).hexdigest() == h, sec
    for rule in load_rules():
        when = str(rule.when).lower()  # the conditions only (an explanation may say "struck")
        assert "vehicle_type" not in when and "truck" not in when and "articulated" not in when, rule.id

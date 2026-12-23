"""Generate the Credits & licenses data from the actual dependency manifests (make licenses).

  python scripts/licenses.py           # write frontend/src/credits/licenses.json
  python scripts/licenses.py --check   # CI: fail if the file is out of date with the manifests

Direct runtime dependencies come from backend/requirements.txt (the part above "# dev") and the "dependencies" of
frontend/package.json. Licence and homepage come from each package's installed metadata (Python: importlib.metadata;
JavaScript: node_modules/<name>/package.json). The plain-words purpose of each direct dependency is written by hand
below; a new dependency without one fails the script. The full list of installed runtime packages (transitive) is
included too; it depends on the platform it was generated on (recorded in the file).

--check compares only what doesn't depend on the platform: the direct dependencies' names and pinned versions (and,
for JavaScript, the version installed from the lockfile). It needs no installed packages, so it runs in CI.
"""

from __future__ import annotations

import argparse
import json
import platform
import re
import sys
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REQS = ROOT / "backend" / "requirements.txt"
PKG = ROOT / "frontend" / "package.json"
LOCK = ROOT / "frontend" / "package-lock.json"
NODE = ROOT / "frontend" / "node_modules"
OUT = ROOT / "frontend" / "src" / "credits" / "licenses.json"

PURPOSE = {
    # backend
    "fastapi": "Runs the app's local web server (the interface the browser talks to).",
    "uvicorn": "Serves the app on this computer.",
    "pydantic": "Checks the shape of every request and every saved file.",
    "pyyaml": "Reads the traffic-rule and vehicle-type files.",
    "python-multipart": "Receives uploaded videos and evidence files.",
    "pypdf": "Linux and Windows: reads the text of an uploaded police report PDF to suggest form fields.",
    "numpy": "Number crunching behind every measurement.",
    "opencv-python": "Reads video frames and does the image geometry (OpenCV).",
    "av": "Decodes video to raw frames the same way on every computer (PyAV, with its own FFmpeg).",
    "librosa": "Listens to the audio track to help find the moment of impact.",
    "scipy": "Maths helpers: filtering and optimisation.",
    "filterpy": "Smooths each vehicle's measured path (Kalman filter and RTS smoother).",
    "shapely": "Works out when the two vehicles' outlines touch.",
    "ultralytics": "Runs the vehicle and traffic-light detector and the tracker (YOLO11 + ByteTrack).",
    "lap": "Matches detections to tracks from one frame to the next (used by the tracker).",
    "torch": "Runs the detector's neural network.",
    "torchvision": "Image operations the detector needs.",
    "coremltools": "Optional, macOS: runs the detector on Apple's Neural Engine (Core ML).",
    "pyobjc-framework-vision": "macOS: reads speed numbers burned into dashcam video with Apple's on-device text "
    "recognition.",
    # frontend
    "react": "Builds the user interface.",
    "react-dom": "Puts the user interface on the page.",
    "three": "Draws the 3D replay.",
    "@react-three/fiber": "Connects the 3D replay to the user interface.",
    "@react-three/drei": "Ready-made 3D helpers: camera controls, labels, model loading.",
    "@react-three/postprocessing": "Image effects for the 3D replay: ambient occlusion and anti-aliasing.",
    "postprocessing": "The effect pipeline underneath the 3D replay's ambient occlusion and anti-aliasing.",
    "zustand": "Keeps the replay's time and play/pause in step across the screen.",
    "@fontsource/ibm-plex-sans": "The IBM Plex Sans typeface, bundled so the app loads no outside fonts.",
    "@fontsource/ibm-plex-serif": "The IBM Plex Serif typeface (headings), bundled.",
    "@fontsource/ibm-plex-mono": "The IBM Plex Mono typeface (numbers and hashes), bundled.",
    "@fontsource/newsreader": "The Newsreader serif typeface (display headings), bundled.",
    "@fontsource/manrope": "The Manrope typeface (interface and body text), bundled.",
    "@fontsource-variable/geist": "The Geist typeface (interface and body text), bundled.",
    "@fontsource-variable/geist-mono": "The Geist Mono typeface (measured numbers and code), bundled.",
    "@fontsource-variable/source-serif-4": "The Source Serif 4 typeface (headlines), bundled.",
    "@playwright/test": "Browser automation for the end-to-end test and the screenshot scripts (development only).",
    "@fontsource/public-sans": (
        "The Public Sans typeface (all text in the interface), bundled so the app loads no outside fonts."
    ),
    "@fontsource/jetbrains-mono": "The JetBrains Mono typeface (measured numbers and hashes), bundled.",
}


def _norm(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def python_direct() -> list[dict]:
    out = []
    for ln in REQS.read_text().split("# dev")[0].splitlines():
        ln = ln.split("#")[0].strip()
        if not ln:
            continue
        spec, _, marker = ln.partition(";")
        m = re.match(r"([A-Za-z0-9_.\-]+)(\[[^\]]*\])?==([^\s;]+)", spec.strip())
        if not m:
            sys.exit(f"unpinned requirement: {ln}")
        out.append({"name": _norm(m.group(1)), "version": m.group(3), "platform": marker.strip() or None})
    return out


def node_direct() -> list[dict]:
    deps = json.loads(PKG.read_text())["dependencies"]
    lock = json.loads(LOCK.read_text())["packages"]
    return [{"name": n, "range": r, "version": lock[f"node_modules/{n}"]["version"]} for n, r in sorted(deps.items())]


def _py_license(dist: metadata.Distribution) -> str:
    md = dist.metadata
    expr = md.get("License-Expression")
    if expr:
        return expr
    cls = [c.split("::")[-1].strip() for c in md.get_all("Classifier") or [] if c.startswith("License ::")]
    cls = [c for c in cls if c != "OSI Approved"]
    lic = (md.get("License") or "").strip()
    if cls:
        return " / ".join(dict.fromkeys(cls))
    return lic.splitlines()[0][:80] if lic and lic.upper() != "UNKNOWN" else "see project"


# Homepages in a package's metadata that no longer answer (checked by following every Credits link): point at the
# source.
URL_OVERRIDE = {"uvicorn": "https://github.com/encode/uvicorn"}  # www.uvicorn.org timed out, 2026-12-16


def _py_url(dist: metadata.Distribution) -> str | None:
    md = dist.metadata
    name = (md.get("Name") or "").lower()
    if name in URL_OVERRIDE:
        return URL_OVERRIDE[name]
    for u in md.get_all("Project-URL") or []:
        label, _, url = u.partition(",")
        if label.strip().lower() in ("homepage", "home", "source", "repository", "source code"):
            return url.strip()
    return md.get("Home-page") or None


def _py_requires(dist: metadata.Distribution) -> list[str]:
    out = []
    for r in dist.requires or []:
        if "extra ==" in r:
            continue
        name = re.match(r"[A-Za-z0-9_.\-]+", r)
        if name:
            out.append(_norm(name.group(0)))
    return out


def python_all(direct: list[dict]) -> list[dict]:
    seen: dict[str, dict] = {}
    todo = [d["name"] for d in direct]
    while todo:
        n = todo.pop()
        if n in seen:
            continue
        try:
            dist = metadata.distribution(n)
        except metadata.PackageNotFoundError:
            continue
        seen[n] = {"name": n, "version": dist.version, "license": _py_license(dist)}
        todo += _py_requires(dist)
    return sorted(seen.values(), key=lambda d: d["name"])


def _node_meta(name: str) -> dict:
    p = NODE / name / "package.json"
    return json.loads(p.read_text()) if p.is_file() else {}


def _node_license(meta: dict) -> str:
    lic = meta.get("license")
    if isinstance(lic, dict):
        lic = lic.get("type")
    if lic:
        return lic
    for f in sorted((NODE / meta.get("name", "")).glob("LICEN[CS]E*")) if meta.get("name") else []:
        first = next((ln.strip() for ln in f.read_text(errors="replace").splitlines() if ln.strip()), "")
        if first:
            return f"{first} (from its licence file)"
    return "see project"


def _node_url(meta: dict) -> str | None:
    if meta.get("homepage"):
        return meta["homepage"]
    repo = meta.get("repository")
    url = repo.get("url") if isinstance(repo, dict) else repo
    return re.sub(r"^git\+|\.git$", "", url) if url else None


def node_all(direct: list[dict]) -> list[dict]:
    seen: dict[str, dict] = {}
    todo = [d["name"] for d in direct]
    while todo:
        n = todo.pop()
        if n in seen:
            continue
        meta = _node_meta(n)
        if not meta:
            continue
        seen[n] = {"name": n, "version": meta.get("version"), "license": _node_license(meta)}
        todo += list((meta.get("dependencies") or {}).keys())
    return sorted(seen.values(), key=lambda d: d["name"])


def build() -> dict:
    py = python_direct()
    js = node_direct()
    missing = [d["name"] for d in py + js if d["name"] not in PURPOSE]
    if missing:
        sys.exit(f"add a plain-words purpose for: {', '.join(missing)} (scripts/licenses.py PURPOSE)")
    for d in py:
        try:
            dist = metadata.distribution(d["name"])
            d |= {"license": _py_license(dist), "url": _py_url(dist), "installed": dist.version}
        except metadata.PackageNotFoundError:
            d |= {"license": "not installed here", "url": None, "installed": None}
        d["purpose"] = PURPOSE[d["name"]]
    for d in js:
        meta = _node_meta(d["name"])
        d |= {"license": _node_license(meta), "url": _node_url(meta), "purpose": PURPOSE[d["name"]]}
    return {
        "_generated_by": "make licenses (backend/scripts/licenses.py); do not edit by hand",
        "generated_on": f"{platform.system()} {platform.machine()}, Python {platform.python_version()}",
        "backend": py,
        "frontend": js,
        "backend_all": python_all(py),
        "frontend_all": node_all(js),
    }


def check() -> int:
    if not OUT.is_file():
        print(f"{OUT} is missing: run make licenses")
        return 1
    have = json.loads(OUT.read_text())
    want_py = [(d["name"], d["version"]) for d in python_direct()]
    want_js = [(d["name"], d["version"]) for d in node_direct()]
    got_py = [(d["name"], d["version"]) for d in have.get("backend", [])]
    got_js = [(d["name"], d["version"]) for d in have.get("frontend", [])]
    bad = []
    if got_py != want_py:
        bad.append(f"backend: file has {sorted(set(got_py) ^ set(want_py))} out of step with requirements.txt")
    if got_js != want_js:
        bad.append(f"frontend: file has {sorted(set(got_js) ^ set(want_js))} out of step with package.json/lockfile")
    for msg in bad:
        print(msg)
    if bad:
        print("Credits & licenses data is out of date: run make licenses and commit the result.")
    return 1 if bad else 0


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if a.check:
        sys.exit(check())
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(build(), indent=1) + "\n")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()

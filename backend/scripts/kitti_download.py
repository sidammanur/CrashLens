"""Download KITTI raw drives (synced + rectified) and their calibration into backend/data/kitti (gitignored).

KITTI raw is CC BY-NC-SA 3.0: noncommercial use, with attribution. Read the terms at
https://www.cvlibs.net/datasets/kitti/index.php ("Copyright") and pass --accept-license to confirm you have.
Cite: A. Geiger, P. Lenz, C. Stiller, R. Urtasun, "Vision meets Robotics: The KITTI Dataset", IJRR 2013.

  python scripts/kitti_download.py                                  # prints the license terms and stops
  python scripts/kitti_download.py --dry-run                        # + file sizes (HTTP HEAD only) and disk check
  python scripts/kitti_download.py --accept-license                 # drives listed in validation/kitti_drives.json
  python scripts/kitti_download.py --accept-license 2011_09_26_drive_0001
  python scripts/kitti_download.py --accept-license --tracking      # tracking benchmark: images, labels, calib, OXTS

Nothing touches the network until the license text has been printed.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import urllib.request
import zipfile
from pathlib import Path

BASE = "https://s3.eu-central-1.amazonaws.com/avg-kitti/raw_data"
BACKEND = Path(__file__).resolve().parents[1]
DEST = BACKEND / "data" / "kitti"
TRACKING_BASE = "https://s3.eu-central-1.amazonaws.com/avg-kitti"
TRACKING_DEST = BACKEND / "data" / "kitti_tracking"
# Left colour images (15.8 GB), labels, calibration and the OXTS GPS/IMU record of each sequence. No Velodyne.
TRACKING_FILES = (
    "data_tracking_label_2.zip",
    "data_tracking_calib.zip",
    "data_tracking_oxts.zip",
    "data_tracking_image_2.zip",
)
MANIFEST = BACKEND.parent / "validation" / "kitti_drives.json"


LICENSE_URL = "https://www.cvlibs.net/datasets/kitti/index.php"  # "Copyright" section states the license
DATA_URL = "https://www.cvlibs.net/datasets/kitti/raw_data.php"
CC_URL = "https://creativecommons.org/licenses/by-nc-sa/3.0/"
LICENSE = f"""\
========================================================================================================
KITTI raw data license: read before passing --accept-license
  Terms:   {LICENSE_URL}  ("Copyright" section; covers all KITTI datasets)
  Data:    {DATA_URL}
  License: Creative Commons Attribution-NonCommercial-ShareAlike 3.0  {CC_URL}
By passing --accept-license you state that you have read those pages and agree, in short, to:
  1. Attribution: credit KITTI and cite Geiger, Lenz, Stiller, Urtasun, "Vision meets Robotics: The KITTI
     Dataset", IJRR 2013, wherever you publish results computed from it (the README's Validation section does).
  2. NonCommercial: use it only for non-commercial purposes (research, education, a portfolio project).
     No use in a product or service you sell, and no results from it in commercial material.
  3. ShareAlike: anything you redistribute that is built from the data (e.g. derived frames or videos) must be
     under the same license. CrashLens never commits the data (backend/data/ is gitignored).
This summary is not the license; the pages above are.
========================================================================================================"""


def remote_size(url: str) -> int | None:
    req = urllib.request.Request(url, method="HEAD")
    try:
        with urllib.request.urlopen(req, timeout=20) as r:  # noqa: S310 - fixed https host
            return int(r.headers.get("Content-Length", 0)) or None
    except OSError:
        return None


def plan(drives: list[str]) -> list[tuple[str, int | None]]:
    """(url, bytes) per file, from HTTP HEAD; prints the size, disk and time budget."""
    files = []
    for date in sorted({d[:10] for d in drives}):
        files.append(f"{BASE}/{date}_calib.zip")
    files += [f"{BASE}/{d}/{d}_sync.zip" for d in drives]
    sized = [(u, remote_size(u)) for u in files]
    total = sum(n or 0 for _, n in sized)
    for u, n in sized:
        print(f"  {u.rsplit('/', 1)[1]:42s} {n / 1e6:9.1f} MB" if n else f"  {u.rsplit('/', 1)[1]:42s}   size unknown")
    DEST.mkdir(parents=True, exist_ok=True)
    free = shutil.disk_usage(DEST).free
    need = 2 * total  # zips are kept (re-runs skip them) + extracted PNG/binary data of about the same size
    print(
        f"download total: {total / 1e9:.2f} GB · disk needed ≈ {need / 1e9:.1f} GB (zips + extracted) · "
        f"free at {DEST}: {free / 1e9:.0f} GB"
    )
    print(
        f"download time at 50 / 100 / 500 Mbit/s: {total * 8 / 50e6 / 60:.0f} / {total * 8 / 100e6 / 60:.0f} / "
        f"{total * 8 / 500e6 / 60:.0f} min (arithmetic from the sizes above, not a measurement)"
    )
    if free < need:
        sys.exit(f"not enough disk: need ≈ {need / 1e9:.1f} GB, have {free / 1e9:.1f} GB")
    return sized


def fetch(url: str, out: Path) -> None:
    if out.exists():
        print(f"have {out.name}")
        return
    tmp = out.with_suffix(".part")
    print(f"downloading {url}")
    with urllib.request.urlopen(url) as r, open(tmp, "wb") as fh:  # noqa: S310 - fixed https host
        total = int(r.headers.get("Content-Length", 0))
        got = 0
        while chunk := r.read(1 << 20):
            fh.write(chunk)
            got += len(chunk)
            if total:
                print(f"\r  {got >> 20}/{total >> 20} MB", end="", flush=True)
    print()
    tmp.rename(out)


def download_tracking(dry_run: bool) -> None:
    sized = [(f"{TRACKING_BASE}/{f}", remote_size(f"{TRACKING_BASE}/{f}")) for f in TRACKING_FILES]
    total = sum(n or 0 for _, n in sized)
    for u, n in sized:
        print(f"  {u.rsplit('/', 1)[1]:32s} {n / 1e6:9.1f} MB" if n else f"  {u.rsplit('/', 1)[1]:32s}   size unknown")
    TRACKING_DEST.mkdir(parents=True, exist_ok=True)
    free = shutil.disk_usage(TRACKING_DEST).free
    print(f"download total: {total / 1e9:.2f} GB · disk needed ≈ {2 * total / 1e9:.1f} GB · free: {free / 1e9:.0f} GB")
    if dry_run:
        print("dry run: nothing downloaded")
        return
    if free < 2 * total:
        sys.exit("not enough disk")
    for u, _ in sized:
        z = TRACKING_DEST / u.rsplit("/", 1)[1]
        fetch(u, z)
        with zipfile.ZipFile(z) as zf:
            zf.extractall(TRACKING_DEST)
    print(f"done: {TRACKING_DEST}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("drives", nargs="*", help="e.g. 2011_09_26_drive_0001 (default: the validation manifest)")
    ap.add_argument("--accept-license", action="store_true", help="you have read and accept the KITTI terms")
    ap.add_argument(
        "--dry-run", action="store_true", help="print sizes and the disk check (HTTP HEAD only); download nothing"
    )
    ap.add_argument(
        "--tracking", action="store_true", help="the tracking benchmark (make eval-kitti) instead of raw drives"
    )
    a = ap.parse_args()
    print(LICENSE, flush=True)
    if not (a.accept_license or a.dry_run):
        sys.exit("Not downloading. Read the terms above, then rerun with --accept-license (or --dry-run for sizes).")
    if a.tracking:
        download_tracking(a.dry_run)
        return
    drives = a.drives or [d["drive"] for d in json.loads(MANIFEST.read_text())["drives"]]
    print(f"{len(drives)} drive(s): {', '.join(drives)}")
    plan(drives)
    if a.dry_run:
        print("dry run: nothing downloaded")
        return
    for drive in drives:
        date = drive[:10]
        for name in (f"{date}_calib.zip", f"{drive}/{drive}_sync.zip"):
            z = DEST / Path(name).name
            fetch(f"{BASE}/{name}", z)
            with zipfile.ZipFile(z) as zf:
                zf.extractall(DEST)
    print(f"done: {DEST}")


if __name__ == "__main__":
    main()

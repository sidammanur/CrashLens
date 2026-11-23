"""Download KITTI raw drives (synced + rectified) and their calibration into backend/data/kitti (gitignored).

KITTI raw is CC BY-NC-SA 3.0: noncommercial use, with attribution. Read the terms at
https://www.cvlibs.net/datasets/kitti/raw_data.php and pass --accept-license to confirm you have.
Cite: A. Geiger, P. Lenz, C. Stiller, R. Urtasun, "Vision meets Robotics: The KITTI Dataset", IJRR 2013.

  python scripts/kitti_download.py --accept-license                 # drives listed in validation/kitti_drives.json
  python scripts/kitti_download.py --accept-license 2011_09_26_drive_0001
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.request
import zipfile
from pathlib import Path

BASE = "https://s3.eu-central-1.amazonaws.com/avg-kitti/raw_data"
BACKEND = Path(__file__).resolve().parents[1]
DEST = BACKEND / "data" / "kitti"
MANIFEST = BACKEND.parent / "validation" / "kitti_drives.json"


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


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("drives", nargs="*", help="e.g. 2011_09_26_drive_0001 (default: the validation manifest)")
    ap.add_argument("--accept-license", action="store_true", help="you have read and accept the KITTI terms")
    a = ap.parse_args()
    if not a.accept_license:
        sys.exit("KITTI raw is CC BY-NC-SA 3.0 (noncommercial). Read the terms, then rerun with --accept-license.")
    drives = a.drives or [d["drive"] for d in json.loads(MANIFEST.read_text())["drives"]]
    DEST.mkdir(parents=True, exist_ok=True)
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

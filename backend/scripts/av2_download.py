"""Download a small Argoverse 2 Sensor subset for evaluation (make av2-download): front-centre camera only.

Argoverse 2 is licensed CC BY-NC-SA 4.0 (https://www.argoverse.org/about.html#terms-of-use): non-commercial use,
attribution, share-alike. Cite: B. Wilson et al., "Argoverse 2: Next Generation Datasets for Self-Driving Perception
and Forecasting", NeurIPS Datasets and Benchmarks 2021. The data goes to backend/data/av2 (gitignored) and is never
committed.

  python scripts/av2_download.py                      # prints the terms and stops
  python scripts/av2_download.py --dry-run            # sizes only
  python scripts/av2_download.py --accept-license     # the first 25 validation logs (sorted by log id)

Per log: sensors/cameras/ring_front_center/*.jpg, annotations.feather (3D cuboids), city_SE3_egovehicle.feather
(ego poses), calibration/{intrinsics,egovehicle_SE3_sensor}.feather and map/ (the log's HD map), from the public bucket
https://argoverse.s3.us-east-1.amazonaws.com/datasets/av2/sensor/val/ (anonymous HTTPS).
"""

from __future__ import annotations

import argparse
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

BUCKET = "https://argoverse.s3.us-east-1.amazonaws.com/"
PREFIX = "datasets/av2/sensor/val/"
NS = "{http://s3.amazonaws.com/doc/2006-03-01/}"
DEST = Path(__file__).resolve().parents[1] / "data" / "av2" / "val"
N_LOGS = 25
LICENSE = """\
========================================================================================================
Argoverse 2 Sensor Dataset: CC BY-NC-SA 4.0 (https://creativecommons.org/licenses/by-nc-sa/4.0/)
Terms of use: https://www.argoverse.org/about.html#terms-of-use
In short: non-commercial use only, with attribution; anything redistributed that is built from the data must carry
the same licence. CrashLens never commits the data (backend/data/ is gitignored). This summary is not the licence.
========================================================================================================"""


def _open(url: str, timeout: int):
    """urlopen with retries: the public bucket sometimes resets connections."""
    for attempt in range(6):
        try:
            return urllib.request.urlopen(url, timeout=timeout)  # noqa: S310 - fixed https host
        except OSError:
            if attempt == 5:
                raise
            time.sleep(2**attempt)


def ls(prefix: str, delimiter: str | None = None) -> tuple[list[tuple[str, int]], list[str]]:
    keys, prefixes, token = [], [], None
    while True:
        q = {"list-type": "2", "prefix": prefix} | ({"delimiter": delimiter} if delimiter else {})
        if token:
            q["continuation-token"] = token
        with _open(BUCKET + "?" + urllib.parse.urlencode(q), 60) as r:
            x = ET.fromstring(r.read())
        keys += [(c.find(NS + "Key").text, int(c.find(NS + "Size").text)) for c in x.findall(NS + "Contents")]
        prefixes += [p.find(NS + "Prefix").text for p in x.findall(NS + "CommonPrefixes")]
        if x.find(NS + "IsTruncated").text != "true":
            return keys, prefixes
        token = x.find(NS + "NextContinuationToken").text


def files_for(log_prefix: str) -> list[tuple[str, int]]:
    cam, _ = ls(log_prefix + "sensors/cameras/ring_front_center/")
    top, _ = ls(log_prefix, "/")
    cal, _ = ls(log_prefix + "calibration/")
    hd, _ = ls(log_prefix + "map/")  # the log's HD map (lane boundaries; ideal-click calibration) and ground height
    want_top = ("annotations.feather", "city_SE3_egovehicle.feather")
    return cam + [k for k in top if k[0].endswith(want_top)] + [k for k in cal if k[0].endswith(".feather")] + hd


def fetch(key: str) -> int:
    out = DEST / key[len(PREFIX) :]
    if out.exists():
        return 0
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(out.suffix + ".part")
    for attempt in range(6):
        try:
            with _open(BUCKET + urllib.parse.quote(key), 120) as r:
                tmp.write_bytes(r.read())
            break
        except OSError:  # a reset mid-body: try the whole file again
            if attempt == 5:
                raise
            time.sleep(2**attempt)
    tmp.rename(out)
    return out.stat().st_size


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--accept-license", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--logs", type=int, default=N_LOGS)
    a = ap.parse_args()
    print(LICENSE, flush=True)
    if not (a.accept_license or a.dry_run):
        sys.exit("Not downloading. Read the terms above, then rerun with --accept-license (or --dry-run).")
    _, logs = ls(PREFIX, "/")
    logs = sorted(logs)[: a.logs]
    plan = [(lg, files_for(lg)) for lg in logs]
    total = sum(s for _, fs in plan for _, s in fs)
    print(f"{len(logs)} logs, {sum(len(fs) for _, fs in plan)} files, {total / 1e9:.2f} GB", flush=True)
    if a.dry_run:
        return
    DEST.mkdir(parents=True, exist_ok=True)
    (DEST / "logs.txt").write_text("\n".join(lg.rstrip("/").rsplit("/", 1)[1] for lg in logs) + "\n")
    done = 0
    with ThreadPoolExecutor(8) as pool:
        for lg, fs in plan:
            done += sum(pool.map(fetch, [k for k, _ in fs]))
            print(f"  {lg.rstrip('/').rsplit('/', 1)[1]}: {done / 1e9:.2f} GB so far", flush=True)
    print(f"done: {DEST}")


if __name__ == "__main__":
    main()

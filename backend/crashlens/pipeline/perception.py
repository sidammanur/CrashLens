"""Perception stage (plan Step 2): YOLO11 + ByteTrack over the extracted frames -> detections.json.

- Vehicles, people, traffic lights and stop signs per frame, with stable track ids.
- Track cleanup: drop flicker (< 5 frames) and stitch a track that re-appears within 3 frames / 40 px.
- Traffic-light colour: HSV pixel count in red / yellow / green bands, then a 5-frame majority vote per light.

The detector is injectable (`DETECTOR`) so tests run without the model. The real one loads
`backend/models/yolo11s.pt` (downloaded by Ultralytics on first use) and runs on Apple-silicon MPS when available.
"""

from __future__ import annotations

import itertools
import json
import logging
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable
from pathlib import Path

import cv2
import numpy as np

from .. import perf
from ..schemas import VEHICLE_CLASSES, DetFrame, DetObject, Detections, FramesManifest, TrackSummary, VideoInfo
from . import frames as frames_stage
from .status import write_json_atomic, write_status

log = logging.getLogger(__name__)

MODELS_DIR = Path(__file__).resolve().parents[2] / "models"
MODEL_NAME = "yolo11s.pt"
KEEP = {0: "person", 2: "car", 3: "motorcycle", 5: "bus", 7: "truck", 9: "traffic_light", 11: "stop_sign"}
MIN_TRACK_FRAMES = 5
STITCH_GAP_FRAMES = 5
STITCH_DIST_FRAC = 40 / 1280  # 40 px at 1280 wide, scaled to the clip
VOTE_WINDOW = 5

# (track id or None, class name, (x1, y1, x2, y2), confidence) for each object in one frame.
RawObject = tuple[int | None, str, tuple[float, float, float, float], float]
Detector = Callable[[list[Path]], Iterable[list[RawObject]]]


def yolo_detector(paths: list[Path]) -> Iterable[list[RawObject]]:
    from ultralytics import YOLO

    from .ultralytics_quiet import quiet_ultralytics

    quiet_ultralytics()  # no analytics from this process, before the model loads

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    weights = MODELS_DIR / MODEL_NAME
    model = YOLO(str(weights) if weights.is_file() else MODEL_NAME)  # a fresh model = a fresh tracker per case
    if not weights.is_file() and Path(MODEL_NAME).is_file():
        Path(MODEL_NAME).replace(weights)
    device = perf.device()  # (b) CRASHLENS_DEVICE; auto = MPS when available
    args = dict(classes=list(KEEP), conf=0.25, imgsz=1280, device=device, verbose=False, agnostic_nms=True)
    unit = perf.coreml_unit()
    if unit is not None:  # (d) the exported model takes one image of a fixed size
        cm = _coreml_model(unit)
        yield from _batched_single_pass(cm, paths, {**args, "imgsz": list(COREML_IMGSZ), "device": "cpu"}, 1)
        return
    if perf.yolo_batch() > 0:
        yield from _batched_single_pass(model, paths, args, perf.yolo_batch())
        return
    for p in paths:
        # ByteTrack ids, plus the plain detections: the tracker drops boxes it can't match yet (e.g. a car
        # filling the frame as it turns across the camera), and those are the frames that matter most.
        src = p if isinstance(p, np.ndarray) else str(p)  # (a) an in-memory frame skips the JPEG decode
        rt = model.track(src, persist=True, tracker="bytetrack.yaml", **args)[0]
        rp = model.predict(src, **args)[0]
        tracked = []
        if rt.boxes is not None and rt.boxes.id is not None:
            tracked = list(zip(rt.boxes.xyxy.tolist(), rt.boxes.id.int().tolist()))
        objs: list[RawObject] = []
        if rp.boxes is not None and len(rp.boxes):
            for box, cls, conf in zip(rp.boxes.xyxy.tolist(), rp.boxes.cls.int().tolist(), rp.boxes.conf.tolist()):
                tid = max(((iou(box, tb), t) for tb, t in tracked), default=(0.0, None))
                objs.append((tid[1] if tid[0] >= 0.6 else None, KEEP[cls], tuple(float(c) for c in box), float(conf)))  # type: ignore[arg-type]
        yield objs


COREML_IMGSZ = (736, 1280)  # (h, w): 1280-wide frames letterboxed like the PyTorch path (720 -> 736, stride 32)
COREML_UNITS = {"cpu": "CPU_ONLY", "gpu": "CPU_AND_GPU", "ane": "CPU_AND_NE"}


def _coreml_model(unit: str):
    """(d) YOLO11s exported to Core ML (FP16, `make coreml-export`), loaded on the requested compute unit.

    Ultralytics opens Core ML models with coremltools' default (all units), so the constructor is wrapped while the
    backend is built (on the first prediction, a warm-up on a blank frame)."""
    import functools

    import coremltools as ct
    from ultralytics import YOLO

    from .ultralytics_quiet import quiet_ultralytics

    quiet_ultralytics()  # no analytics from this process, before the model loads

    pkg = MODELS_DIR / "yolo11s.mlpackage"
    if not pkg.exists():
        raise FileNotFoundError(f"{pkg} is missing: run `make coreml-export` first")
    model = YOLO(str(pkg), task="detect")
    original = ct.models.MLModel
    ct.models.MLModel = functools.partial(original, compute_units=getattr(ct.ComputeUnit, COREML_UNITS[unit]))
    try:
        model.predict(np.zeros((720, 1280, 3), np.uint8), imgsz=list(COREML_IMGSZ), verbose=False)
    finally:
        ct.models.MLModel = original
    return model


def _objects(boxes, tracked) -> list[RawObject]:
    """Plain detections, each given the id of the tracked box it overlaps (IoU >= 0.6), if any."""
    objs: list[RawObject] = []
    if boxes is not None and len(boxes):
        for box, cls, conf in zip(boxes.xyxy.tolist(), boxes.cls.int().tolist(), boxes.conf.tolist()):
            tid = max(((iou(box, tb), t) for tb, t in tracked), default=(0.0, None))
            objs.append((tid[1] if tid[0] >= 0.6 else None, KEEP[cls], tuple(float(c) for c in box), float(conf)))  # type: ignore[arg-type]
    return objs


def _batched_single_pass(model, sources, args: dict, batch: int) -> Iterable[list[RawObject]]:
    """(c) One YOLO pass per frame, `batch` frames per call, with ByteTrack fed from those same detections.

    The original loop ran the network twice per frame: once inside model.track() and once in model.predict(),
    with identical arguments, so both passes produce the same boxes. Here the boxes from a single (batched) pass go
    straight into a ByteTrack instance configured exactly like Ultralytics' own (bytetrack.yaml, frame_rate=30,
    no update on frames without detections)."""
    from ultralytics.trackers.byte_tracker import BYTETracker

    from .ultralytics_quiet import quiet_ultralytics

    quiet_ultralytics()
    from ultralytics.utils import IterableSimpleNamespace, yaml_load
    from ultralytics.utils.checks import check_yaml

    tracker = BYTETracker(args=IterableSimpleNamespace(**yaml_load(check_yaml("bytetrack.yaml"))), frame_rate=30)
    it = iter(sources)
    while chunk := [p if isinstance(p, np.ndarray) else str(p) for p in itertools.islice(it, batch)]:
        for rp in model.predict(chunk, batch=batch, **args):
            tracked = []
            det = rp.boxes.cpu().numpy() if rp.boxes is not None else []
            if len(det):
                tracks = tracker.update(det, rp.orig_img)
                if len(tracks):
                    tracked = list(zip(tracks[:, :4].tolist(), tracks[:, 4].astype(int).tolist()))
            yield _objects(rp.boxes, tracked)


def iou(a, b) -> float:
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


DETECTOR: Detector = yolo_detector


# ------------------------------------------------------------------ traffic-light colour
def light_state(crop_bgr: np.ndarray) -> str:
    """Colour of the lit lamp in a traffic-light crop.

    The lit lamp is the brightest compact blob, clearly brighter than the rest of the head. That matters because
    US housings are often painted yellow: in sunlight the housing itself is bright and yellow, and counting tinted
    pixels over the whole crop reads it as a lit yellow lamp. Lamps usually clip to a near-white core on camera,
    so the colour comes from the blob's tint and halo, else from which third of a vertical head it sits in.
    Tiny crops (a head a few pixels across) are 'unknown': guessing there is worse than not knowing."""
    if crop_bgr.size == 0 or crop_bgr.shape[1] < 8 or crop_bgr.shape[0] < 20:
        return "unknown"  # too few pixels to resolve which lamp is lit
    hsv = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2HSV)
    h, s, v = (hsv[..., k].astype(int) for k in range(3))
    med = float(np.median(v))
    peak = float(np.percentile(v, 97))
    if peak < 150 or peak - med < 60:  # no lamp clearly brighter than the housing
        return "unknown"
    bright = (v >= max(150, med + 0.6 * (peak - med))).astype(np.uint8)
    n, lab, stats, cent = cv2.connectedComponentsWithStats(bright)
    if n < 2:
        return "unknown"
    k = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    area = stats[k, cv2.CC_STAT_AREA]
    rows, cols = crop_bgr.shape[:2]
    bw, bh = stats[k, cv2.CC_STAT_WIDTH], stats[k, cv2.CC_STAT_HEIGHT]
    if area > 0.45 * rows * cols or bh > 0.6 * rows:  # a big bright area is sunlit housing or sky, not a lamp
        return "unknown"
    blob = lab == k
    ring = cv2.dilate(blob.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)  # core + halo
    tinted = ring & (s >= 40) & (v >= 90)
    counts = {
        "red": int(np.count_nonzero(tinted & ((h < 10) | (h > 165)))),
        "yellow": int(np.count_nonzero(tinted & (h >= 12) & (h <= 35))),
        "green": int(np.count_nonzero(tinted & (h >= 40) & (h <= 100))),
    }
    best = max(counts, key=lambda c: counts[c])
    if counts[best] >= 3 and counts[best] >= 0.6 * sum(counts.values()):
        return best
    if rows >= 1.6 * cols and bw <= 0.8 * cols:  # vertical head: position of the lit lamp
        frac = float(cent[k][1]) / rows
        return "red" if frac < 0.36 else "yellow" if frac < 0.64 else "green"
    return "unknown"


def majority(states: list[str], window: int = VOTE_WINDOW) -> list[str]:
    """Centered sliding-window majority over the known states (LEDs flicker on camera)."""
    out = []
    half = window // 2
    for k in range(len(states)):
        win = [s for s in states[max(0, k - half) : k + half + 1] if s != "unknown"]
        out.append(Counter(win).most_common(1)[0][0] if win else "unknown")
    return out


# ------------------------------------------------------------------ track cleanup
_GROUP = {"car": "veh", "truck": "veh", "bus": "veh", "motorcycle": "veh"}


def attach_untracked(frames: list[list[DetObject]], width: int) -> None:
    """Give an untracked vehicle box the id of the track it continues (seen within 3 frames, overlapping or
    within a size-scaled reach). Runs forward so a chain of untracked boxes keeps extending the track."""
    last: dict[int, tuple[int, DetObject]] = {}
    max_d = STITCH_DIST_FRAC * width
    for i, objs in enumerate(frames):
        taken = {o.track for o in objs if o.track >= 0}
        for o in objs:
            if o.track >= 0 or o.cls not in VEHICLE_CLASSES:
                continue
            best: tuple[float, int] | None = None
            for tid, (j, lo) in last.items():
                if tid in taken or not 0 < i - j <= 3 or _GROUP.get(lo.cls) != _GROUP.get(o.cls):
                    continue
                ov = iou(lo.bbox, o.bbox)
                d = float(
                    np.hypot(
                        (lo.bbox[0] + lo.bbox[2] - o.bbox[0] - o.bbox[2]) / 2,
                        (lo.bbox[1] + lo.bbox[3] - o.bbox[1] - o.bbox[3]) / 2,
                    )
                )
                diag = float(np.hypot(lo.bbox[2] - lo.bbox[0], lo.bbox[3] - lo.bbox[1]))
                if ov > 0.05 or d <= max(max_d, 0.6 * diag) * (i - j):
                    score = ov - d / (diag + 1e-6)
                    if best is None or score > best[0]:
                        best = (score, tid)
            if best:
                o.track = best[1]
                taken.add(best[1])
        for o in objs:
            if o.track >= 0 and o.cls in VEHICLE_CLASSES:
                last[o.track] = (i, o)


def clean_tracks(frames: list[list[DetObject]], width: int) -> list[list[DetObject]]:
    """Attach untracked boxes, stitch re-identified tracks, then drop short vehicle/person tracks."""
    attach_untracked(frames, width)
    spans: dict[int, list[tuple[int, DetObject]]] = defaultdict(list)
    for i, objs in enumerate(frames):
        for o in objs:
            if o.track >= 0:
                spans[o.track].append((i, o))

    def centre(o: DetObject) -> tuple[float, float]:
        return ((o.bbox[0] + o.bbox[2]) / 2, (o.bbox[1] + o.bbox[3]) / 2)

    def root(t: int) -> int:
        while t in remap:
            t = remap[t]
        return t

    max_d = STITCH_DIST_FRAC * width
    order = sorted(spans, key=lambda t: spans[t][0][0])
    remap: dict[int, int] = {}
    for tid in order:
        first_i, first_o = spans[tid][0]
        best: tuple[float, int] | None = None
        for other in order:
            if root(other) == root(tid):
                continue
            last_i, last_o = spans[other][-1]
            if not (0 < first_i - last_i <= STITCH_GAP_FRAMES):
                continue
            if _GROUP.get(first_o.cls, first_o.cls) != _GROUP.get(last_o.cls, last_o.cls):
                continue
            (ax, ay), (bx, by) = centre(first_o), centre(last_o)
            d = float(np.hypot(ax - bx, ay - by))
            diag = float(np.hypot(last_o.bbox[2] - last_o.bbox[0], last_o.bbox[3] - last_o.bbox[1]))
            reach = max(max_d, 0.6 * diag) * (first_i - last_i)  # big, near boxes move far between frames
            if d <= reach and (best is None or d < best[0]):
                best = (d, other)
        if best:
            remap[tid] = root(best[1])
    for objs in frames:
        for o in objs:
            if o.track >= 0:
                o.track = root(o.track)

    merge_interleaved(frames, max_d)
    counts = Counter(o.track for objs in frames for o in objs if o.track >= 0)
    out = []
    for objs in frames:
        keep = []
        for o in objs:
            if (o.cls in VEHICLE_CLASSES or o.cls == "person") and (o.track < 0 or counts[o.track] < MIN_TRACK_FRAMES):
                continue
            keep.append(o)
        out.append(keep)
    return out


def merge_interleaved(frames: list[list[DetObject]], max_d: float) -> None:
    """Merge vehicle tracks that never appear in the same frame and hand over smoothly where one stops and
    the other starts (a tracker flipping ids back and forth on one car)."""

    def by_track() -> dict[int, dict[int, DetObject]]:
        out: dict[int, dict[int, DetObject]] = defaultdict(dict)
        for i, objs in enumerate(frames):
            for o in objs:
                if o.track >= 0 and o.cls in VEHICLE_CLASSES:
                    out[o.track][i] = o
        return out

    changed = True
    while changed:
        changed = False
        tracks = by_track()
        ids = sorted(tracks, key=lambda t: -len(tracks[t]))
        for a in ids:
            for b in ids:
                if a == b or not tracks[a] or not tracks[b] or set(tracks[a]) & set(tracks[b]):
                    continue
                ok, joins = True, 0
                fa = tracks[a]
                for i in sorted(
                    tracks[b]
                ):  # each b box must continue from a nearby earlier a box, or lead into a later one
                    prev = [j for j in fa if 0 < i - j <= STITCH_GAP_FRAMES]
                    nxt = [j for j in fa if 0 < j - i <= STITCH_GAP_FRAMES]
                    near = [fa[j] for j in prev + nxt]
                    if not near:
                        continue
                    o = tracks[b][i]
                    lo = min(near, key=lambda q: abs(((q.bbox[0] + q.bbox[2]) - (o.bbox[0] + o.bbox[2])) / 2))
                    d = float(
                        np.hypot(
                            (lo.bbox[0] + lo.bbox[2] - o.bbox[0] - o.bbox[2]) / 2,
                            (lo.bbox[1] + lo.bbox[3] - o.bbox[1] - o.bbox[3]) / 2,
                        )
                    )
                    diag = float(np.hypot(lo.bbox[2] - lo.bbox[0], lo.bbox[3] - lo.bbox[1]))
                    if iou(lo.bbox, o.bbox) > 0.05 or d <= max(max_d, 0.6 * diag) * STITCH_GAP_FRAMES:
                        joins += 1
                    else:
                        ok = False
                        break
                if ok and joins:
                    for objs in frames:
                        for o in objs:
                            if o.track == b:
                                o.track = a
                    changed = True
                    break
            if changed:
                break


def summarize(frames: list[list[DetObject]]) -> list[TrackSummary]:
    per: dict[int, list[tuple[int, DetObject]]] = defaultdict(list)
    for i, objs in enumerate(frames):
        for o in objs:
            if o.track >= 0 and o.cls in VEHICLE_CLASSES:
                per[o.track].append((i, o))
    out = []
    for tid, items in per.items():
        cls = Counter(o.cls for _, o in items).most_common(1)[0][0]
        out.append(
            TrackSummary(
                track=tid,
                cls=cls,
                first=items[0][0],
                last=items[-1][0],
                n=len(items),
                mean_conf=round(sum(o.conf for _, o in items) / len(items), 3),
            )
        )
    return sorted(out, key=lambda s: -s.n)


# ------------------------------------------------------------------ static regions (hood, dashboard, overlays)
def static_mask(gray_frames: list[np.ndarray]) -> tuple[np.ndarray, int | None]:
    """(Consecutive frames.) Pixels that never change while the world moves past: the camera car's hood/dashboard (a
    contiguous band at the bottom of the frame) plus textured overlays such as stickers, mounts and the timestamp.
    Returns a uint8 mask (255 = static, never road or another vehicle) and the hood's first row (None when no hood
    is visible)."""
    h, w = gray_frames[0].shape[:2]
    fs = [f.astype(np.float32) for f in gray_frames]
    diff = np.mean([np.abs(fs[i + 1] - fs[i]) for i in range(len(fs) - 1)], axis=0)
    diff = cv2.GaussianBlur(diff, (0, 0), 2)
    grad = np.mean(
        [cv2.magnitude(cv2.Sobel(f, cv2.CV_32F, 1, 0), cv2.Sobel(f, cv2.CV_32F, 0, 1)) for f in fs[::4]], axis=0
    )
    still = diff < 4.0
    # Hood line: road rows always have something sweeping through them (lane dashes, texture, other cars); the hood
    # never does. Per row, the strongest frame-to-frame change seen anywhere along it, median-filtered so a thin
    # burned-in text strip (the timestamp) doesn't read as road. Scan up from the bottom while it stays low.
    dstack = np.stack([np.abs(fs[i + 1] - fs[i]) for i in range(len(fs) - 1)])
    peak = np.percentile(dstack, 99, axis=(0, 2))
    k = max(3, int(0.08 * h)) | 1
    peak = np.array([float(np.median(peak[max(0, r - k // 2) : r + k // 2 + 1])) for r in range(h)])
    # ...and across how much of the row's width something ever moved (a corner timestamp covers a small part).
    width_moved = (dstack.max(axis=0) > 25).mean(axis=1)
    width_moved = np.array([float(np.median(width_moved[max(0, r - 2) : r + 3])) for r in range(h)])
    hood_row = None
    r = h - 1
    while r > int(0.5 * h) and (peak[r] < 20.0 or width_moved[r] < 0.1):
        r -= 1
    if r < h - 1 - int(0.03 * h):  # at least ~3% of the frame height is a hood/dashboard band
        hood_row = r + 1
    mask = np.zeros((h, w), np.uint8)
    if hood_row is not None:
        mask[max(0, hood_row - 4) :, :] = 255  # a few rows of margin above the hood line
    overlay = (still & (grad > 25)).astype(np.uint8) * 255  # static AND textured: stickers, text, mounts
    overlay = cv2.morphologyEx(overlay, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    overlay = cv2.dilate(overlay, np.ones((9, 9), np.uint8))
    # keep only sizeable blobs (scattered still texture on a distant building is not an overlay)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(overlay)
    for k in range(1, n):
        if stats[k, cv2.CC_STAT_AREA] >= 0.002 * h * w:
            mask[lab == k] = 255
    return mask, hood_row


def drop_static_boxes(frames: list[list[DetObject]], mask: np.ndarray, hood_row: int | None) -> None:
    """Remove vehicle/person boxes that sit mostly on the camera car's own hood/dashboard (a mount or sticker seen as
    a 'car'). Only the hood band vetoes a box: a vehicle followed at a steady gap is also nearly still in the image."""
    if hood_row is None:
        return
    mask = mask.copy()
    mask[: max(0, hood_row - 4), :] = 0
    for objs in frames:
        keep = []
        for o in objs:
            if o.cls in VEHICLE_CLASSES or o.cls == "person":
                x1, y1, x2, y2 = (int(round(c)) for c in o.bbox)
                region = mask[max(0, y1) : max(0, y2), max(0, x1) : max(0, x2)]
                if region.size and float(region.mean()) / 255 > 0.5:
                    continue
            keep.append(o)
        objs[:] = keep


# ------------------------------------------------------------------ runner
def detect(
    case_dir: Path,
    detector: Detector | None = None,
    stream: Iterable | None = None,
    wait: Callable[[], None] | None = None,
) -> Detections:
    """stream (pipelined mode): frames arriving from a concurrent extraction; wait() returns once it has finished
    (its manifest and in-memory frames are only complete then)."""
    vinfo = VideoInfo.model_validate(json.loads((case_dir / "video.json").read_text()))
    det = detector or DETECTOR
    raw_frames: list[list[DetObject]] = []

    def collect(sources, n_hint: int | None) -> None:
        for k, objs in enumerate(det(sources)):
            raw_frames.append(
                [
                    DetObject(track=-1 if tid is None else int(tid), cls=cls, bbox=bbox, conf=round(conf, 3))
                    for tid, cls, bbox, conf in objs
                ]
            )
            if k % 5 == 0:
                pct = 100 * (k + 1) / n_hint if n_hint else 0
                write_status(
                    case_dir,
                    "detecting",
                    pct,
                    "Finding vehicles and traffic lights and following each one "
                    f"(frame {k + 1}{' of ' + str(n_hint) if n_hint else ''})",
                )

    if stream is not None:
        collect(stream, None)
        if wait is not None:
            wait()
    manifest = FramesManifest.model_validate(json.loads((case_dir / "frames.json").read_text()))
    paths = [case_dir / manifest.dir / f.file for f in manifest.frames]
    n = len(paths)
    mem = frames_stage.cached_frames(case_dir / manifest.dir) if perf.memory_frames() or stream is not None else None
    if mem is not None and len(mem) != n:
        mem = None
    if stream is None:
        collect(mem if mem is not None else paths, n)
    raw_frames = raw_frames[:n]
    raw_frames += [[] for _ in range(n - len(raw_frames))]
    # Static regions from the frames before the impact (after it the camera is often knocked around).
    pre = [p for f, p in zip(manifest.frames, paths) if f.t < manifest.impact_t_clip - 0.3] or paths
    if mem is not None:
        sample = [cv2.cvtColor(mem[k], cv2.COLOR_BGR2GRAY) for k in range(min(30, len(pre)))]
    else:
        sample = [
            cv2.imread(str(p), cv2.IMREAD_GRAYSCALE) for p in pre[:30]
        ]  # consecutive frames: true frame-to-frame change
    sample = [g for g in sample if g is not None]
    hood_row = None
    if len(sample) >= 3:
        mask, hood_row = static_mask(sample)
        cv2.imwrite(str(case_dir / "static_mask.png"), mask)
        drop_static_boxes(raw_frames, mask, hood_row)
    # The analysed frames' own size: a road-camera crop of an edited / broadcast video is smaller than the source.
    if sample:
        fh, fw = sample[0].shape[:2]
    else:
        first = mem[0] if mem is not None and mem else cv2.imread(str(paths[0])) if paths else None
        fh, fw = first.shape[:2] if first is not None else (vinfo.height, vinfo.width)
    frames = clean_tracks(raw_frames, fw)

    # Traffic-light colour per box, then a vote along each light's track.
    lights: dict[int, list[DetObject]] = defaultdict(list)
    for i, objs in enumerate(frames):
        img = None
        for o in objs:
            if o.cls != "traffic_light":
                continue
            if img is None:
                img = mem[i] if mem is not None else cv2.imread(str(paths[i]))
            x1, y1, x2, y2 = (int(round(c)) for c in o.bbox)
            crop = (
                img[max(0, y1) : max(0, y2), max(0, x1) : max(0, x2)]
                if img is not None
                else np.zeros((0, 0, 3), np.uint8)
            )
            o.state = light_state(crop)  # type: ignore[assignment]
            lights[o.track].append(o)
    for tid, items in lights.items():
        if tid >= 0:
            for o, s in zip(items, majority([o.state or "unknown" for o in items])):
                o.state = s  # type: ignore[assignment]

    return Detections(
        evidence_sha256=vinfo.evidence_sha256,
        fps=manifest.fps,
        width=fw,
        height=fh,
        model=MODEL_NAME if det is yolo_detector else getattr(det, "__name__", "custom"),
        frames=[DetFrame(i=f.i, t=f.t, objects=objs) for f, objs in zip(manifest.frames, frames)],
        tracks=summarize(frames),
        hood_row=hood_row,
    )


def run_detect(case_dir: Path, stream: Iterable | None = None, wait: Callable[[], bool] | None = None) -> bool:
    """Detection stage. Ends in `awaiting_calibration` (True) or `failed` (False). With a stream (pipelined mode),
    wait() joins the extraction and says whether it succeeded."""
    try:
        write_status(case_dir, "detecting", 0, "Getting ready to find vehicles")
        ok = [True]

        def joined() -> None:
            ok[0] = wait() if wait is not None else True
            if not ok[0]:
                raise _ExtractionFailed

        dets = detect(case_dir, stream=stream, wait=joined if stream is not None else None)
        write_json_atomic(case_dir / "detections.json", dets.model_dump())
        nv = len(dets.tracks)
        nl = sum(
            1 for f in dets.frames for o in f.objects if o.cls == "traffic_light" and o.state not in (None, "unknown")
        )
        msg = f"{nv} vehicle track{'s' if nv != 1 else ''} found" + (
            f"; traffic light colour read in {nl} boxes" if nl else ""
        )
        write_status(case_dir, "awaiting_calibration", 100, msg)
        return True
    except _ExtractionFailed:
        return False  # the extraction already wrote its own failure status
    except Exception as e:  # noqa: BLE001
        log.exception("detection failed")
        write_status(
            case_dir,
            "failed",
            0,
            f"Finding vehicles failed: {e} Try analysing the case again; if it keeps failing, upload the video again.",
        )
        return False


class _ExtractionFailed(Exception):
    pass

"""Impact-time estimation (spec 1.3). Pure functions over arrays; no I/O except the optional audio helper."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np

VISUAL_Z_THRESHOLD = 6.0  # no-crash clips score ~2-3; a moving camera plus a car sweeping past can hold a real jolt near 7
AUDIO_Z_THRESHOLD = 6.0
AGREE_WINDOW_S = 0.5
_MAD_TO_SIGMA = 1.4826


def robust_z(x: np.ndarray) -> np.ndarray:
    """Median/MAD z-score. The scale is floored so a perfectly static series can't divide by ~0."""
    if x.size == 0:
        return x.astype(float)
    med = float(np.median(x))
    mad = float(np.median(np.abs(x - med))) * _MAD_TO_SIGMA
    scale = max(mad, 0.05 * max(abs(med), 1e-9), 0.1)
    return (x - med) / scale


def peak_time(series: np.ndarray, times: np.ndarray, threshold: float) -> tuple[float | None, float | None]:
    """Time of the onset of the dominant peak, and its z-score; (None, peak z) if below threshold.

    The onset is the first sample of the contiguous run above the threshold that contains the peak,
    so a multi-frame shake is dated to its first violent frame, not its loudest.
    """
    if series.size == 0:
        return None, None
    z = robust_z(series)
    k = int(np.argmax(z))
    zmax = float(z[k])
    if zmax < threshold:
        return None, zmax
    onset = k  # walk back through the contiguous run of samples above the detection threshold
    while onset > 0 and z[onset - 1] >= threshold:
        onset -= 1
    return float(times[onset]), zmax


def candidates(series: np.ndarray, times: np.ndarray, threshold: float, k: int = 3,
               min_sep_s: float = 8.0) -> list[tuple[float, float]]:
    """Up to k distinct jolts above threshold, strongest first, at least min_sep_s apart, each dated to its onset
    (first sample of the run above threshold). A long drive has potholes and speed bumps too, so the user picks."""
    if series.size == 0:
        return []
    z = robust_z(series)
    out: list[tuple[float, float]] = []
    for idx in np.argsort(z)[::-1]:
        if z[idx] < threshold or len(out) >= k:
            break
        if any(abs(times[idx] - t) < min_sep_s for t, _ in out):
            continue
        onset = int(idx)
        while onset > 0 and z[onset - 1] >= threshold:
            onset -= 1
        out.append((float(times[onset]), float(z[idx])))
    return out


def combine(visual_t: float | None, audio_t: float | None) -> float | None:
    """Earliest time where both cues agree within 0.5 s; else visual; else audio; else None."""
    if visual_t is not None and audio_t is not None and abs(visual_t - audio_t) <= AGREE_WINDOW_S:
        return min(visual_t, audio_t)
    if visual_t is not None:
        return visual_t
    return audio_t


def ffmpeg_available() -> bool:
    return shutil.which("ffmpeg") is not None


def audio_onset(video_path: Path) -> tuple[float | None, float | None] | None:
    """Audio impact cue via librosa. Returns None when unavailable (no ffmpeg, no audio, any failure)."""
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None:
        return None
    try:
        import librosa

        with tempfile.TemporaryDirectory() as tmp:
            wav = Path(tmp) / "audio.wav"
            proc = subprocess.run(
                [ffmpeg, "-y", "-i", str(video_path), "-vn", "-ac", "1", "-ar", "22050", str(wav)],
                capture_output=True,
                timeout=120,
            )
            if proc.returncode != 0 or not wav.is_file():
                return None
            y, sr = librosa.load(str(wav), sr=22050, mono=True)
        if y.size < sr // 2:
            return None
        env = librosa.onset.onset_strength(y=y, sr=sr)
        times = librosa.times_like(env, sr=sr)
        return peak_time(np.asarray(env), np.asarray(times), AUDIO_Z_THRESHOLD)
    except Exception:  # noqa: BLE001 - audio is a bonus cue; never fail ingest because of it
        return None

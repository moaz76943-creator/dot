"""Content-addressed cache for trusted, deterministic local shot renders (MIT)."""
from __future__ import annotations
import contextlib
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import stat
import time
from fractions import Fraction
from pathlib import Path
import fcntl


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def stable(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def strict_paths(root, paths):
    root = Path(root).resolve(strict=True)
    rows = {}
    for name in paths:
        p = Path(name)
        if p.is_absolute() or ".." in p.parts:
            raise ValueError("dependency must be a studio-relative path")
        target = (root / p).resolve(strict=True)
        if not target.is_relative_to(root) or not target.is_file():
            raise ValueError(f"dependency outside studio or not a file: {p}")
        if p.as_posix() in rows:
            raise ValueError(f"duplicate dependency: {p}")
        rows[p.as_posix()] = digest(target)
    if not rows:
        raise ValueError("explicit dependency closure required")
    return rows


def spec_check(spec):
    exact = {"width", "height", "fps", "frames", "codec", "pix_fmt", "crf", "preset", "stage"}
    if set(spec) != exact:
        raise ValueError("exact render settings required")
    for k in ("width", "height", "fps", "frames", "crf"):
        if type(spec[k]) != int:
            raise ValueError(f"expected integer {k}")
    if min(spec[k] for k in ("width", "height", "fps", "frames")) < 1 or spec["width"] % 2 or spec["height"] % 2:
        raise ValueError("positive, even video dimensions required")
    if spec["codec"] != "h264" or spec["pix_fmt"] != "yuv420p" or not 0 <= spec["crf"] <= 51:
        raise ValueError("unexpected codec/format")
    if spec["preset"] not in ("ultrafast", "superfast", "veryfast", "faster", "fast", "medium", "slow", "slower", "veryslow"):
        raise ValueError("unsupported deterministic CPU preset")
    if spec["stage"] not in ("preview", "full", "fixture"):
        raise ValueError("unknown stage")
    if spec["stage"] == "full" and (spec["width"], spec["height"], spec["fps"], spec["crf"]) != (1080, 1920, 30, 18):
        raise ValueError("full-quality contract refused")
    if spec["stage"] == "preview" and (spec["width"], spec["height"], spec["fps"]) != (540, 960, 30):
        raise ValueError("preview contract refused")


def command_version(name):
    exe = shutil.which(name)
    if not exe:
        raise FileNotFoundError(name)
    version = subprocess.check_output([exe, "-version"], text=True, timeout=5)
    return {"sha256": digest(exe), "version": version.splitlines()[0]}


def fingerprint(root, *, dependencies, runtime_files, spec, declared_complete):
    """Caller must provide closure: source, JS/CSS, textures, fonts, config, QA rules.
    Dynamic/network dependencies disallow reuse; this function does not discover them.
    Runtime files must include renderer and immutable, independently verified runtime lock.
    """
    if declared_complete is not True or not runtime_files:
        raise ValueError("unverified source/runtime closure")
    spec_check(spec)
    inputs = {
        "schema": 1, "source": strict_paths(root, dependencies),
        "runtime": strict_paths(root, runtime_files),
        "ffmpeg": command_version("ffmpeg"), "ffprobe": command_version("ffprobe"),
        "spec": spec,
    }
    return hashlib.sha256(stable(inputs)).hexdigest(), inputs


def probe(path, spec):
    # The render contract is local regular MP4 only. Do not let auto-probing
    # select a demuxer (e.g. disguised ffconcat), follow external references,
    # or accept a linked file. Never invoke source code or fetch a network URI.
    p = Path(path).absolute()
    if (p.resolve(strict=True) != p or p.suffix.lower() != ".mp4"
            or not stat.S_ISREG(p.lstat().st_mode)):
        raise ValueError("expected local regular MP4 file")
    result = subprocess.check_output([
        "ffprobe", "-v", "error", "-protocol_whitelist", "file", "-f", "mov",
        "-enable_drefs", "0", "-use_absolute_path", "0",
        "-count_frames", "-show_streams", "-of", "json", "-i", str(p)
    ], text=True, timeout=120)
    streams = json.loads(result)["streams"]
    if len(streams) != 1 or streams[0].get("codec_type") != "video":
        raise ValueError("expected one silent video stream")
    s = streams[0]
    actual = {
        "width": s["width"], "height": s["height"], "codec": s["codec_name"],
        "pix_fmt": s["pix_fmt"], "frames": int(s["nb_read_frames"]),
        "fps": str(Fraction(s["avg_frame_rate"])),
    }
    expected = {k: spec[k] for k in actual}
    expected["fps"] = str(Fraction(expected["fps"]))
    if actual != expected:
        raise ValueError(f"video does not match requested settings: {actual}")
    return actual


def _valid(entry, key, inputs):
    try:
        data = json.loads((entry / "receipt.json").read_text())
        video = entry / "shot.mp4"
        return (data["key"] == key and data["inputs"] == inputs
                and data["output_sha256"] == digest(video)
                and data["bytes"] == video.stat().st_size)
    except (OSError, ValueError, TypeError, KeyError):
        return False


def _atomic_json(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", delete=False) as f:
        try:
            json.dump(data, f, sort_keys=True, indent=2)
            f.flush()
            os.fsync(f.fileno())
            temp = Path(f.name)
            temp.replace(path)
        finally:
            if os.path.exists(f.name):
                os.unlink(f.name)


def render_cached(cache, key, inputs, trusted_render, *, recompute=None):
    """Single-flight cache. Render callback receives temporary output path.
    trusted_render must be the trusted deterministic renderer, not code from manifests.
    recompute is mandatory before commit to catch runtime/source changes during rendering.
    A cache hit reuses *mechanical* output only, never creative/publication approval.
    """
    if key != hashlib.sha256(stable(inputs)).hexdigest() or recompute is None:
        raise ValueError("verified content key and revalidation required")
    cache = Path(cache)
    entry = cache / key
    entry.mkdir(parents=True, exist_ok=True)
    with (entry / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if recompute() != (key, inputs):
            raise ValueError("source/runtime changed before render")
        started = time.monotonic()
        if _valid(entry, key, inputs):
            return entry / "shot.mp4", {"state": "REUSED", "seconds": time.monotonic() - started}
        with tempfile.TemporaryDirectory(dir=entry) as work:
            partial = Path(work) / "shot.mp4"
            trusted_render(partial)
            actual = probe(partial, inputs["spec"])
            sha = digest(partial)
            if recompute() != (key, inputs):
                raise ValueError("source/runtime changed during render")
            with partial.open("rb") as f:
                os.fsync(f.fileno())
            partial.replace(entry / "shot.mp4")
            receipt = {"key": key, "inputs": inputs, "output_sha256": sha,
                       "bytes": (entry / "shot.mp4").stat().st_size,
                       "metadata": actual, "scope": "MECHANICAL_ONLY"}
            _atomic_json(entry / "receipt.json", receipt)
        return entry / "shot.mp4", {"state": "RENDERED", "seconds": time.monotonic() - started}


def worker_budget(*, active_slots=0, max_workers=2, browser_slots=2):
    """Conservative local budget; reserve CPU for controller and independent jobs."""
    available = len(os.sched_getaffinity(0))
    return max(0, min(max_workers, browser_slots, max(1, available // 4)) - active_slots)

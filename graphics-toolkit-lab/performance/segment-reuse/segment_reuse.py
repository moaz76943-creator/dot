"""Exact silent H.264 segment reuse and auditable stream-copy concatenation (MIT)."""
from __future__ import annotations
import hashlib
import json
import os
import subprocess
import tempfile
import time
from fractions import Fraction
from pathlib import Path

SIGNATURE = ("codec_name", "codec_tag_string", "profile", "level", "width", "height",
             "coded_width", "coded_height", "pix_fmt", "field_order", "has_b_frames",
             "sample_aspect_ratio", "color_range", "color_space", "color_transfer",
             "color_primaries", "chroma_location", "r_frame_rate", "avg_frame_rate",
             "time_base", "extradata_hash", "side_data_list")


def sha(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def run(argv):
    return subprocess.check_output(argv, text=True, timeout=180, stderr=subprocess.PIPE)


MOV_ONLY = ["-protocol_whitelist", "file", "-f", "mov",
            "-enable_drefs", "0", "-use_absolute_path", "0"]


def local_mp4(path):
    """Resolve only local regular MP4 files; demuxer also forced, not inferred."""
    p = Path(path).resolve(strict=True)
    if not p.is_file() or p.suffix.lower() != ".mp4":
        raise ValueError("expected local regular MP4 file")
    return p


def metadata(path):
    p = local_mp4(path)
    result = json.loads(run(["ffprobe", "-v", "error", *MOV_ONLY, "-show_streams", "-show_format",
                             "-show_packets", "-show_data_hash", "sha256", "-of", "json", "-i", str(p)]))
    streams = result["streams"]
    if len(streams) != 1 or streams[0].get("codec_name") != "h264":
        raise ValueError("only one silent H.264 stream is supported")
    s = streams[0]
    fmt = result["format"]
    sig = {k: s.get(k) for k in SIGNATURE}
    if ("mp4" not in fmt["format_name"] or not sig["extradata_hash"]
            or s["pix_fmt"] != "yuv420p" or s["field_order"] != "progressive"):
        raise ValueError("unsupported format/codec or missing extradata")
    tb, fps = Fraction(s["time_base"]), Fraction(s["avg_frame_rate"])
    if fps != 30 or Fraction(s["r_frame_rate"]) != fps:
        raise ValueError("expected CFR 30fps")
    step = 1 / (tb * fps)
    if step.denominator != 1:
        raise ValueError("nonintegral timestamp step")
    step = int(step)
    packets = result["packets"]
    n = len(packets)
    if not n or int(s["nb_frames"]) != n or int(s["start_pts"]) != 0:
        raise ValueError("invalid frame inventory or nonzero start")
    if (int(s["duration_ts"]) != n * step
            or abs(Fraction(fmt["duration"]) - Fraction(n, fps)) > Fraction(1, 100000)):
        raise ValueError("duration mismatch")
    if "K" not in packets[0]["flags"] or int(packets[0]["pts"]) != 0:
        raise ValueError("segment does not begin at keyframe")
    pts = [int(p["pts"]) for p in packets]
    dts = [int(p["dts"]) for p in packets]
    if sorted(pts) != list(range(0, n * step, step)):
        raise ValueError("missing, duplicate or irregular presentation timestamps")
    if dts != list(range(dts[0], dts[0] + n * step, step)):
        raise ValueError("irregular decode timestamps")
    normalized = []
    for packet in packets:
        if int(packet["duration"]) != step or not packet.get("data_hash"):
            raise ValueError("invalid duration or missing packet hash")
        normalized.append((int(packet["pts"]), int(packet["dts"]), step, packet["data_hash"]))
    return {"signature": sig, "frames": n, "step": step, "dts_start": dts[0],
            "packets": normalized, "sha256": sha(path), "seconds": float(Fraction(n, fps))}


def compatible(rows):
    if not rows:
        raise ValueError("empty segment list")
    first = rows[0]
    for row in rows[1:]:
        if (row["signature"] != first["signature"]
                or row["step"] != first["step"] or row["dts_start"] != first["dts_start"]):
            raise ValueError("codec/timebase/decode-delay mismatch")


def packet_sequence(rows):
    offset = 0
    expected = []
    for row in rows:
        expected.extend((pts + offset, dts + offset, dur, h) for pts, dts, dur, h in row["packets"])
        offset += row["frames"] * row["step"]
    return expected


def decoded_frames(path):
    p = local_mp4(path)
    text = run(["ffmpeg", "-v", "error", "-nostdin", "-threads", "1", *MOV_ONLY, "-i", str(p),
                "-map", "0:v:0", "-an", "-c:v", "rawvideo", "-threads", "1",
                "-pix_fmt", "yuv420p", "-f", "framehash", "-hash", "sha256", "-"])
    rows = [tuple(field.strip() for field in line.split(",")) for line in text.splitlines()
            if line and not line.startswith("#")]
    if not rows or any(int(row[2]) != i or int(row[3]) != 1 for i, row in enumerate(rows)):
        raise ValueError("decoded frame timeline not contiguous")
    return [row[-1] for row in rows]


def concat_exact(paths, output):
    start = time.monotonic()
    sources = [local_mp4(p) for p in paths]
    out = Path(output).resolve()
    if out in sources or out.exists() or not out.parent.is_dir() or out.suffix.lower() != ".mp4":
        raise ValueError("output must be a new local file outside the sources")
    rows = [metadata(p) for p in sources]
    compatible(rows)
    preflight_seconds = time.monotonic() - start
    with tempfile.TemporaryDirectory(prefix=".segment-copy-", dir=out.parent) as tmp:
        temp = Path(tmp)
        lines = ["ffconcat version 1.0"]
        for i, src in enumerate(sources):
            name = f"segment-{i:04d}.mp4"
            (temp / name).symlink_to(src)
            lines.append(f"file '{name}'")
        (temp / "segments.ffconcat").write_text("\n".join(lines) + "\n")
        partial = temp / "result.mp4"
        t = time.monotonic()
        timescale = Fraction(rows[0]["signature"]["time_base"])
        if timescale.numerator != 1:
            raise ValueError("unsupported video timescale")
        run(["ffmpeg", "-v", "error", "-nostdin", "-f", "concat", "-safe", "1",
             "-protocol_whitelist", "file", "-auto_convert", "0", "-i", str(temp / "segments.ffconcat"),
             "-map", "0:v:0", "-an", "-c:v", "copy", "-video_track_timescale",
             str(timescale.denominator), "-movflags", "+faststart", str(partial)])
        copy_seconds = time.monotonic() - t
        t = time.monotonic()
        final = metadata(partial)
        compatible([rows[0], final])
        expected = packet_sequence(rows)
        if final["packets"] != expected:
            raise ValueError("compressed packets or presentation/decode order differ")
        if [sha(p) for p in sources] != [r["sha256"] for r in rows]:
            raise ValueError("source changed during concatenation")
        exact_packet_seconds = time.monotonic() - t
        t = time.monotonic()
        inputs = [decoded_frames(p) for p in sources]
        actual = decoded_frames(partial)
        expected_frames = [h for group in inputs for h in group]
        if actual != expected_frames or len(actual) != final["frames"]:
            raise ValueError("decoded ordered frames differ")
        if [sha(p) for p in sources] != [r["sha256"] for r in rows]:
            raise ValueError("source changed during decoded verification")
        decode_seconds = time.monotonic() - t
        with partial.open("rb") as f:
            os.fsync(f.fileno())
        # Atomic create; never overwrite an existing result.
        os.link(partial, out)
    return {"result": "PASS", "scope": "SILENT_VISUAL_ASSEMBLY_ONLY",
            "stream_copy": True, "packet_bytes_order_exact": True, "decoded_pixels_order_exact": True,
            "inputs": [{"sha256": r["sha256"], "frames": r["frames"], "seconds": r["seconds"]} for r in rows],
            "output_sha256": final["sha256"], "output_bytes": out.stat().st_size,
            "output_frames": final["frames"], "output_seconds": final["seconds"],
            "signature": final["signature"],
            "decoded_order_sha256": hashlib.sha256("\n".join(actual).encode()).hexdigest(),
            "segment_first_last_decoded": [[f[0], f[-1]] for f in inputs],
            "preflight_seconds": preflight_seconds, "copy_seconds": copy_seconds,
            "packet_verification_seconds": exact_packet_seconds, "decoded_verification_seconds": decode_seconds,
            "elapsed_seconds": time.monotonic() - start}

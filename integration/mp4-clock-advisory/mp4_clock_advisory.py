"""Data-only native video clock receipt comparison; no I/O, remux or gate override."""
from fractions import Fraction
import re

MAX_FRAMES = 18000
HEX64 = re.compile(r"[0-9a-f]{64}\Z")
HEX32 = re.compile(r"[0-9a-f]{32}\Z")
LABEL = re.compile(r"[a-zA-Z0-9_. -]{1,64}\Z")
FIELDS = {
    "container", "streams", "video_streams", "audio_streams", "signature",
    "fps", "time_base", "track_duration_ticks", "container_duration",
    "packets", "decoded_pts", "decoded_md5", "decoder_exit", "decoder_warnings",
    "media_sha256",
}
SIGNATURE = {"codec", "codec_tag", "width", "height", "pix_fmt", "extradata_sha256"}
PACKET = {"pts", "dts", "duration", "size", "flags", "sha256"}

class ClockError(ValueError):
    """Receipt incompatible or insufficient; hold without fallback."""

def need(cond, msg):
    if not cond:
        raise ClockError(msg)

def exact(value, keys):
    need(type(value) is dict and set(value) == keys and all(type(k) is str for k in value),
         "missing or extra receipt fields")

def integer(value, lo, hi):
    need(type(value) is int and lo <= value <= hi, "invalid bounded integer")
    return value

def rational(value):
    need(type(value) is list and len(value) == 2, "rational pair required")
    n, d = (integer(v, 1, 10**12) for v in value)
    # Noncanonical equivalent representations accepted only for duration; clocks
    # themselves must be exactly the same raw pair in before/after comparison.
    return Fraction(n, d)

def digest(value, pattern):
    need(type(value) is str and pattern.fullmatch(value) is not None, "digest required")

def inspect_record(r):
    exact(r, FIELDS)
    need(type(r["container"]) is str and r["container"] == "mp4", "MP4 receipt required")
    integer(r["streams"], 1, 1)
    integer(r["video_streams"], 1, 1)
    integer(r["audio_streams"], 0, 0)
    sig = r["signature"]
    exact(sig, SIGNATURE)
    need(type(sig["codec"]) is str and sig["codec"] == "h264" and
         type(sig["codec_tag"]) is str and sig["codec_tag"] == "avc1", "unsupported video stream")
    integer(sig["width"], 16, 3840)
    integer(sig["height"], 16, 3840)
    need(type(sig["pix_fmt"]) is str and sig["pix_fmt"] == "yuv420p", "unsupported pixel format")
    digest(sig["extradata_sha256"], HEX64)
    digest(r["media_sha256"], HEX64)
    integer(r["decoder_exit"], 0, 0)
    need(type(r["decoder_warnings"]) is list and not r["decoder_warnings"], "clean actual decoder receipt required")
    fps, tb = rational(r["fps"]), rational(r["time_base"])
    need(Fraction(1) <= fps <= Fraction(120) and tb <= 1, "unsupported clock rate")
    step = 1 / fps / tb
    need(step.denominator == 1 and 1 <= step.numerator <= 10**8, "nonintegral native frame step")
    step = step.numerator
    packets = r["packets"]
    need(type(packets) is list and 2 <= len(packets) <= MAX_FRAMES, "bounded complete packet list required")
    n = len(packets)
    ticks = n * step
    pts, dts = [], []
    for p in packets:
        exact(p, PACKET)
        pts.append(integer(p["pts"], 0, ticks-step))
        dts.append(integer(p["dts"], -16*step, ticks-step))
        integer(p["duration"], step, step)
        integer(p["size"], 1, 64_000_000)
        need(type(p["flags"]) is str and p["flags"] in ("K__", "___"), "unsupported/corrupt/discard packet flags")
        digest(p["sha256"], HEX64)
    timeline = list(range(0, ticks, step))
    need(sorted(pts) == timeline, "duplicated/missing/nonuniform presentation timestamps")
    need(dts[0] <= 0 and all(b-a == step for a,b in zip(dts,dts[1:])), "nonuniform decode timestamps")
    need(all(d <= p for d,p in zip(dts,pts)), "decode timestamp after presentation timestamp")
    md5, dp = r["decoded_md5"], r["decoded_pts"]
    need(type(md5) is list and len(md5) == n and type(dp) is list and len(dp) == n, "complete decoded sequence required")
    for i, (m, t) in enumerate(zip(md5, dp)):
        digest(m, HEX32)
        integer(t, timeline[i], timeline[i])
    td = integer(r["track_duration_ticks"], 1, ticks+step)
    cd = rational(r["container_duration"])
    return {"frames": n, "step": step, "ticks": ticks, "duration": ticks*tb,
            "frame_duration": 1/fps, "track_duration_ticks": td, "container_duration": cd}

def compare(before, after, *, independently_verified=False, originals_unchanged=False):
    """Compare trusted complete receipts; flags assert caller evidence, not proof of origin.

    Strict default raises without explicit receipt provenance and original-preservation
    attestations. Recognizes only a single native-frame short metadata duration,
    with exact packet and decoded sequence identity and exact corrected duration.
    """
    need(independently_verified is True and originals_unchanged is True,
         "explicit trusted extraction and original-preservation attestations required")
    b, a = inspect_record(before), inspect_record(after)
    for key in ("container", "streams", "video_streams", "audio_streams", "signature",
                "fps", "time_base", "packets", "decoded_pts", "decoded_md5"):
        need(before[key] == after[key], "before/after identity differs: "+key)
    need(before["media_sha256"] != after["media_sha256"], "different container digest required for metadata correction")
    need(b["container_duration"] == b["duration"]-b["frame_duration"], "not an exact single-frame short container duration")
    need(b["track_duration_ticks"] in (b["ticks"], b["ticks"]-b["step"]), "unexplained original track duration")
    need(a["track_duration_ticks"] == a["ticks"], "corrected track duration not exact")
    need(a["container_duration"] == a["duration"], "corrected container duration not exact")
    duration = a["duration"]
    return {"status": "EXACT_CLOCK_CORRECTION_RECEIPT_MATCH", "frames": a["frames"],
            "native_step_ticks": a["step"], "duration": [duration.numerator, duration.denominator],
            "packet_identity": True, "decoded_sequence_identity": True,
            "original_track_metadata_was_short": b["track_duration_ticks"] != b["ticks"],
            "production_ready": False, "execution_authorized": False, "overrides_actual_gate": False,
            "publication_authorized": False, "auto_repair_performed": False}

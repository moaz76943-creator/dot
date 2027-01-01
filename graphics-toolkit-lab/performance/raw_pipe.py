"""Deterministic raw RGB frame pipe. No shell and no PNG intermediate (MIT)."""
from __future__ import annotations
import subprocess
from shot_cache import spec_check


def encode(path, spec, frames):
    spec_check(spec)
    width, height = spec["width"], spec["height"]
    argv = ["ffmpeg", "-v", "error", "-nostdin", "-y", "-threads", "1",
            "-filter_threads", "1", "-f", "rawvideo", "-pixel_format", "rgb24",
            "-video_size", f"{width}x{height}", "-framerate", str(spec["fps"]),
            "-i", "pipe:0", "-an", "-c:v", "libx264", "-threads", "1",
            "-preset", spec["preset"], "-crf", str(spec["crf"]),
            "-pix_fmt", spec["pix_fmt"], "-movflags", "+faststart", str(path)]
    count = 0
    with subprocess.Popen(argv, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL) as proc:
        try:
            for frame in frames:
                if len(frame) != width * height * 3 or count >= spec["frames"]:
                    raise ValueError("unexpected raw frame length/count")
                proc.stdin.write(frame)
                count += 1
            if count != spec["frames"]:
                raise ValueError("incomplete sequence")
            proc.stdin.close()
            if proc.wait(timeout=60):
                raise RuntimeError("ffmpeg failed")
        except BaseException:
            proc.kill()
            proc.wait()
            raise

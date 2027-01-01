"""Actual FFmpeg fixture + exact decoded frame checks, single CPU worker."""
import concurrent.futures
import hashlib
import json
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from shot_cache import digest, fingerprint, probe, render_cached, spec_check, worker_budget
from raw_pipe import encode

SPEC = dict(width=108, height=192, fps=30, frames=30, codec="h264",
            pix_fmt="yuv420p", crf=18, preset="medium", stage="fixture")


def frames():
    w, h = SPEC["width"], SPEC["height"]
    for i in range(SPEC["frames"]):
        yield bytes(v for y in range(h) for x in range(w)
                    for v in ((x * 2 + i * 7) % 256, (y + i * 5) % 256, ((x + y) * 3) % 256))


def decoded(path):
    b = subprocess.check_output(["ffmpeg", "-v", "error", "-threads", "1",
                                 "-i", str(path), "-f", "rawvideo", "-pix_fmt", "yuv420p",
                                 "-threads", "1", "-"])
    return hashlib.sha256(b).hexdigest()


def png_roundtrip(root, path, raw):
    pattern = str(root / "frame%04d.png")
    prefix = ["ffmpeg", "-v", "error", "-nostdin", "-y", "-threads", "1", "-filter_threads", "1"]
    subprocess.run(prefix + ["-f", "rawvideo", "-pixel_format", "rgb24", "-video_size", "108x192",
                            "-framerate", "30", "-i", "-", "-c:v", "png", "-threads", "1", pattern],
                   input=raw, check=True)
    subprocess.run(prefix + ["-framerate", "30", "-i", pattern, "-an", "-c:v", "libx264",
                             "-threads", "1", "-preset", "medium", "-crf", "18",
                             "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(path)], check=True)


class TestLayer(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="dot-perf-")
        self.root = Path(self.tmp.name)
        for name in ("scene.html", "texture.bin", "renderer.lock"):
            (self.root / name).write_text(name)
        self.cache = self.root / "cache"
        self.raw = list(frames())
        self.calls = 0

    def tearDown(self):
        self.tmp.cleanup()

    def key(self):
        return fingerprint(self.root, dependencies=["scene.html", "texture.bin"],
                           runtime_files=["renderer.lock"], spec=SPEC, declared_complete=True)

    def render(self, path):
        self.calls += 1
        encode(path, SPEC, self.raw)

    def cached(self):
        return render_cached(self.cache, *self.key(), self.render, recompute=self.key)

    def test_cache_and_tampering(self):
        p, a = self.cached()
        q, b = self.cached()
        self.assertEqual((a["state"], b["state"], self.calls), ("RENDERED", "REUSED", 1))
        self.assertEqual(p, q)
        p.write_bytes(b"broken")
        self.assertEqual(self.cached()[1]["state"], "RENDERED")
        self.assertEqual(self.calls, 2)

    def test_runtime_asset_invalidation(self):
        key = self.key()
        (self.root / "texture.bin").write_text("changed texture")
        self.assertNotEqual(key[0], self.key()[0])
        key = self.key()
        (self.root / "renderer.lock").write_text("new runtime")
        self.assertNotEqual(key[0], self.key()[0])

    def test_parallel_single_flight(self):
        with concurrent.futures.ThreadPoolExecutor(2) as pool:
            result = list(pool.map(lambda _: self.cached()[1]["state"], range(2)))
        self.assertCountEqual(result, ["RENDERED", "REUSED"])
        self.assertEqual(self.calls, 1)

    def test_changed_during_render(self):
        key, inputs = self.key()
        def changed(path):
            self.render(path)
            (self.root / "texture.bin").write_text("mutated")
        with self.assertRaisesRegex(ValueError, "changed during"):
            render_cached(self.cache, key, inputs, changed, recompute=self.key)
        self.assertFalse((self.cache / key / "receipt.json").exists())

    def test_incomplete_and_wrong_quality_rejected(self):
        with self.assertRaises(ValueError):
            fingerprint(self.root, dependencies=["scene.html"], runtime_files=["renderer.lock"],
                        spec=SPEC, declared_complete=False)
        with self.assertRaises(ValueError):
            spec_check(dict(SPEC, stage="full"))
        with self.assertRaises(ValueError):
            encode(self.root / "short.mp4", SPEC, self.raw[:-1])
        self.assertEqual(worker_budget(active_slots=2), 0)

    def test_probe_disguised_ffconcat_refused(self):
        valid = self.root / "valid.mp4"
        encode(valid, SPEC, self.raw)
        self.assertEqual(probe(valid, SPEC)["frames"], SPEC["frames"])
        fake = self.root / "disguised.mp4"
        fake.write_text("ffconcat version 1.0\nfile 'valid.mp4'\n")
        # Both references are local. The forced MOV demuxer must reject text,
        # rather than open the valid local clip named by the manifest.
        with self.assertRaises(subprocess.CalledProcessError):
            probe(fake, SPEC)
        linked = self.root / "linked.mp4"
        linked.symlink_to(valid)
        with self.assertRaisesRegex(ValueError, "local regular MP4"):
            probe(linked, SPEC)
        directory = self.root / "directory.mp4"
        directory.mkdir()
        with self.assertRaisesRegex(ValueError, "local regular MP4"):
            probe(directory, SPEC)
        # Test the actual cold-miss path as well as direct probe.
        def disguised_callback(path):
            path.write_text(f"ffconcat version 1.0\nfile '{valid}'\n")
        key, inputs = self.key()
        with self.assertRaises(subprocess.CalledProcessError):
            render_cached(self.cache, key, inputs, disguised_callback, recompute=self.key)
        self.assertFalse((self.cache / key / "receipt.json").exists())
        self.assertFalse((self.cache / key / "shot.mp4").exists())

    def test_pipe_vs_png(self):
        path = self.root / "raw.mp4"
        before = time.monotonic()
        encode(path, SPEC, self.raw)
        direct_sec = time.monotonic() - before
        png_path = self.root / "png.mp4"
        before = time.monotonic()
        png_roundtrip(self.root, png_path, b"".join(self.raw))
        png_sec = time.monotonic() - before
        self.assertEqual(probe(path, SPEC), probe(png_path, SPEC))
        self.assertEqual(decoded(path), decoded(png_path))
        before = time.monotonic()
        cp, a = self.cached()
        miss = time.monotonic() - before
        before = time.monotonic()
        _, b = self.cached()
        hit = time.monotonic() - before
        report = {"fixture": SPEC, "direct_seconds": direct_sec, "png_seconds": png_sec,
                  "png_intermediate_bytes": sum(p.stat().st_size for p in self.root.glob("frame*.png")),
                  "direct_bytes": path.stat().st_size, "png_video_bytes": png_path.stat().st_size,
                  "decoded_sha256": decoded(path), "decoded_equal": True,
                  "container_equal": digest(path) == digest(png_path), "cache_miss_seconds": miss,
                  "cache_hit_seconds": hit, "cache_render_calls": self.calls,
                  "scope": "single tiny synthetic fixture, no full-video or browser speed claim"}
        Path(__file__).with_name("benchmark.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    unittest.main()

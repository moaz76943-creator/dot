"""Native A/B inputs, no re-render. Test result is a review-only concatenation."""
import copy
import json
import subprocess
import shutil
import tempfile
import unittest
from pathlib import Path
from segment_reuse import compatible, concat_exact, decoded_frames, metadata

HERE = Path(__file__).resolve().parent
EVIDENCE = HERE.parent.parent / "core" / "realism-lab" / "evidence"
A = EVIDENCE / "dot-realism-baseline.mp4"
B = EVIDENCE / "dot-realism-enhanced.mp4"


class TestSegmentReuse(unittest.TestCase):
    def test_native_concat_and_exact_order(self):
        with tempfile.TemporaryDirectory(dir="/tmp") as work:
            out = Path(work) / "result.mp4"
            report = concat_exact([A, B], out)
            self.assertEqual(report["output_frames"], 120)
            self.assertEqual(report["output_seconds"], 4)
            self.assertTrue(report["packet_bytes_order_exact"])
            self.assertTrue(report["decoded_pixels_order_exact"])
            self.assertNotEqual(report["segment_first_last_decoded"][0], report["segment_first_last_decoded"][1])
            (HERE / "benchmark.json").write_text(json.dumps(report, indent=2) + "\n")
            shutil.copyfile(out, HERE / "native-A-then-B.mp4")
            with self.assertRaises(ValueError):
                concat_exact([A, B], out)

    def test_incompatible_contract(self):
        a = metadata(A)
        b = metadata(B)
        compatible([a, b])
        for field, value in (("profile", "Main"), ("time_base", "1/90000"), ("extradata_hash", "bad"),
                             ("color_space", "bt2020nc"), ("width", 720)):
            bad = copy.deepcopy(b)
            bad["signature"][field] = value
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "mismatch"):
                compatible([a, bad])
        with self.assertRaises(ValueError):
            compatible([])

    def test_actual_incompatible_timebase(self):
        with tempfile.TemporaryDirectory(dir="/tmp") as work:
            root = Path(work)
            changed = root / "altered.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-protocol_whitelist", "file", "-f", "mov", "-enable_drefs", "0", "-use_absolute_path", "0", "-i", str(B), "-map", "0:v:0",
                            "-c:v", "copy", "-video_track_timescale", "90000", str(changed)],
                           check=True)
            self.assertEqual(metadata(changed)["signature"]["time_base"], "1/90000")
            with self.assertRaisesRegex(ValueError, "mismatch"):
                concat_exact([A, changed], root / "result.mp4")
            self.assertFalse((root / "result.mp4").exists())

    def test_disguised_ffconcat_and_nonregular_rejected(self):
        with tempfile.TemporaryDirectory(dir="/tmp") as work:
            root = Path(work)
            # A completely local text manifest that auto-probing could mistake for input.
            # It contains no network address and deliberately points to only an existing
            # source clip; neither probe nor decode may follow it.
            (root / "reference.mp4").symlink_to(A)
            disguised = root / "disguised.mp4"
            disguised.write_text("ffconcat version 1.0\nfile 'reference.mp4'\n")
            for check in (metadata, decoded_frames):
                with self.subTest(check=check.__name__), self.assertRaises(subprocess.CalledProcessError):
                    check(disguised)
            with self.assertRaises(subprocess.CalledProcessError):
                concat_exact([A, disguised], root / "result.mp4")
            self.assertFalse((root / "result.mp4").exists())
            directory = root / "directory.mp4"
            directory.mkdir()
            with self.assertRaisesRegex(ValueError, "regular MP4"):
                metadata(directory)

    def test_missing_and_corrupt(self):
        with tempfile.TemporaryDirectory(dir="/tmp") as work:
            root = Path(work)
            with self.assertRaises(FileNotFoundError):
                concat_exact([A, root / "missing.mp4"], root / "result.mp4")
            bad = root / "corrupt.mp4"
            bad.write_bytes(b"not a video")
            with self.assertRaises(Exception):
                concat_exact([A, bad], root / "result.mp4")
            self.assertFalse((root / "result.mp4").exists())


if __name__ == "__main__":
    unittest.main()

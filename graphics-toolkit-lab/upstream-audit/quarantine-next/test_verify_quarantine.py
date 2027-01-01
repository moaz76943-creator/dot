import shutil
from pathlib import Path
import tempfile
import unittest
from verify_quarantine import verify, validate_path, VerificationError

ROOT = Path(__file__).parent

class GateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.copy = Path(self.temp.name) / "quarantine"
        shutil.copytree(ROOT, self.copy, ignore=shutil.ignore_patterns("__pycache__"))

    def test_pristine(self):
        self.assertEqual(verify(self.copy)["files"], 22)

    def test_missing(self):
        (self.copy / "manifold/LICENSE").unlink()
        with self.assertRaisesRegex(VerificationError, "missing"):
            verify(self.copy)

    def test_same_size_tamper(self):
        target = self.copy / "gltf/LICENSE.md"
        data = target.read_bytes()
        target.write_bytes(bytes([data[0] ^ 1]) + data[1:])
        with self.assertRaisesRegex(VerificationError, "SHA-256"):
            verify(self.copy)

    def test_extra_and_symlink(self):
        extra = self.copy / "gltf/packages/functions/src/extra.ts"
        extra.write_text("export {};")
        with self.assertRaisesRegex(VerificationError, "extra"):
            verify(self.copy)
        extra.unlink()
        target = self.copy / "gltf/LICENSE.md"
        target.unlink()
        target.symlink_to(ROOT / "gltf/LICENSE.md")
        with self.assertRaisesRegex(VerificationError, "symlink"):
            verify(self.copy)

    def test_traversal_and_manifest_change(self):
        for bad in ("../LICENSE", "/LICENSE", "include//a", "include/./a", "include/../../README.md"):
            with self.subTest(bad=bad), self.assertRaises(VerificationError):
                validate_path("manifold", bad)
        m = self.copy / "MANIFEST.json"
        m.write_bytes(m.read_bytes() + b"\n")
        with self.assertRaisesRegex(VerificationError, "manifest SHA"):
            verify(self.copy)

if __name__ == "__main__":
    unittest.main()

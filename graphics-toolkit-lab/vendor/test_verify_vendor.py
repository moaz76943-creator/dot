import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from verify_vendor import verify


class InventoryTest(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.file = self.root / "sources/x/source.js"
        self.file.parent.mkdir(parents=True)
        self.file.write_bytes(b"abcd")
        self.record = {"path": "sources/x/source.js", "bytes": 4,
                       "sha256": hashlib.sha256(b"abcd").hexdigest()}
        self.manifest = {"schema": "dot.graphics.vendor.v1",
                         "packages": [{"files": [self.record]}]}
        self.write_manifest()

    def write_manifest(self):
        (self.root / "tools_manifest.json").write_text(json.dumps(self.manifest))

    def test_clean(self):
        self.assertFalse(verify(self.root))

    def test_missing(self):
        self.file.unlink()
        self.assertTrue(any(x.startswith("missing:") for x in verify(self.root)))

    def test_changed_equal_size(self):
        self.file.write_bytes(b"abce")
        self.assertTrue(any(x.startswith("changed:") for x in verify(self.root)))

    def test_unexpected(self):
        self.file.with_name("extra.js").touch()
        self.assertTrue(any(x.startswith("unexpected:") for x in verify(self.root)))

    def test_symlink(self):
        self.file.unlink()
        other = self.root / "outside.js"
        other.write_bytes(b"abcd")
        self.file.symlink_to(other)
        self.assertTrue(any(x.startswith("symlink:") for x in verify(self.root)))

    def test_path_traversal(self):
        self.record["path"] = "sources/../outside"
        self.write_manifest()
        self.assertTrue(any(x.startswith("invalid/duplicate") for x in verify(self.root)))

    def test_duplicate(self):
        self.manifest["packages"][0]["files"].append(self.record)
        self.write_manifest()
        self.assertTrue(any(x.startswith("invalid/duplicate") for x in verify(self.root)))


if __name__ == "__main__":
    unittest.main()

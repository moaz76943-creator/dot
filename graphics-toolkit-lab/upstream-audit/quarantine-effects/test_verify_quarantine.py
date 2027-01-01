import shutil
from pathlib import Path
import tempfile
import unittest
from verify_quarantine import verify,validate_path,VerificationError

ROOT=Path(__file__).parent
TARGET="lottie-web/LICENSE.md"

class VerifyTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.copy=Path(temp.name)/"quarantine"
        shutil.copytree(ROOT,self.copy,ignore=shutil.ignore_patterns("__pycache__"))

    def test_pristine(self):
        self.assertEqual(verify(self.copy)["files"],12)

    def test_missing(self):
        (self.copy/TARGET).unlink()
        with self.assertRaisesRegex(VerificationError,"missing"):
            verify(self.copy)

    def test_same_length_tamper(self):
        p=self.copy/TARGET
        b=p.read_bytes()
        p.write_bytes(bytes([b[0]^1])+b[1:])
        with self.assertRaisesRegex(VerificationError,"SHA-256"):
            verify(self.copy)

    def test_extra_symlink_and_empty_dir(self):
        extra=self.copy/"lottie-web/extra.js"
        extra.write_text("never executed")
        with self.assertRaisesRegex(VerificationError,"extra"):
            verify(self.copy)
        extra.unlink()
        d=self.copy/"lottie-web/empty"
        d.mkdir()
        with self.assertRaisesRegex(VerificationError,"directory mismatch"):
            verify(self.copy)
        d.rmdir()
        p=self.copy/TARGET
        p.unlink()
        p.symlink_to(ROOT/TARGET)
        with self.assertRaisesRegex(VerificationError,"symlink"):
            verify(self.copy)

    def test_traversal_and_manifest_tamper(self):
        for p in ("/LICENSE.md","../README.md","player//x","player/./x","player/../../x","unlisted.js"):
            with self.subTest(p=p),self.assertRaises(VerificationError):
                validate_path(p)
        m=self.copy/"MANIFEST.json"
        m.write_bytes(m.read_bytes()+b"\n")
        with self.assertRaisesRegex(VerificationError,"manifest SHA"):
            verify(self.copy)

if __name__=="__main__":
    unittest.main()

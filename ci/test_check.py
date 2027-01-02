import hashlib
import pathlib
import tempfile
import unittest
from check import snapshot,GROUPS

class Tests(unittest.TestCase):
    def fixture(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);p=pathlib.Path(t.name);(p/'example.py').write_text('fixture\n');h=hashlib.sha256((p/'example.py').read_bytes()).hexdigest();(p/'MANIFEST.sha256').write_text(h+'  ./example.py\n');return p
    def test_match(self):self.assertEqual(len(snapshot(self.fixture())[1]),1)
    def test_changed(self):
        p=self.fixture();(p/'example.py').write_text('changed')
        with self.assertRaises(ValueError):snapshot(p)
    def test_missing(self):
        p=self.fixture();(p/'example.py').unlink()
        with self.assertRaises(ValueError):snapshot(p)
    def test_extra(self):
        p=self.fixture();(p/'extra.py').write_text('extra')
        with self.assertRaises(ValueError):snapshot(p)
    def test_symlink(self):
        p=self.fixture();(p/'link').symlink_to(p/'example.py')
        with self.assertRaises(ValueError):snapshot(p)
    def test_path_escape(self):
        p=self.fixture();(p/'MANIFEST.sha256').write_text('a'*64+'  ./../example.py\n')
        with self.assertRaises(ValueError):snapshot(p)
    def test_duplicate(self):
        p=self.fixture();m=p/'MANIFEST.sha256';m.write_text(m.read_text()*2)
        with self.assertRaises(ValueError):snapshot(p)
    def test_groups_fixed(self):self.assertEqual(sum(n for _,_,n in GROUPS),127)

import pathlib,tempfile,unittest,shutil
from verify_upstream import run,BASE
class UpstreamTests(unittest.TestCase):
    def test_clean(self):self.assertTrue(run()['pass'])
    def test_changed(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'up';shutil.copytree(BASE,p)
            f=p/'code/anime/LICENSE.md';b=f.read_bytes();f.write_bytes(bytes([b[0]^1])+b[1:])
            self.assertFalse(run(p)['pass'])
    def test_missing(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'up';shutil.copytree(BASE,p)
            (p/'references/sculta/LICENSE').unlink()
            self.assertFalse(run(p)['pass'])
if __name__=='__main__':unittest.main()

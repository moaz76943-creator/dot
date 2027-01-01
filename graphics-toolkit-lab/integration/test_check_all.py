"""Failure-path tests; never invoke arbitrary subprocesses."""
import subprocess
import hashlib
import tempfile
import unittest
from pathlib import Path
from check_all import Check, run_check, stage_fixture


class TestRunner(unittest.TestCase):
    def test_missing_never_executes(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve()
            (root/"work").mkdir()
            check=Check("missing","work","python",("test.py",),("test.py",))
            def never(*args,**kwargs):
                self.fail("missing check must not execute")
            row=run_check(check,root,run=never)
            self.assertEqual(row["status"],"FAIL")
            self.assertIsNone(row["exit_code"])

    def test_failed_subprocess(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve()
            (root/"work").mkdir()
            (root/"work"/"test.py").write_text("# fixture; mock runner only")
            check=Check("failure","work","python",("test.py",),("test.py",))
            def fail(argv,**kw):
                self.assertEqual(kw["env"]["PYTHONDONTWRITEBYTECODE"],"1")
                self.assertNotIn("NODE_OPTIONS",kw["env"])
                return subprocess.CompletedProcess(argv,7,"intentional fixture failure")
            row=run_check(check,root,run=fail)
            self.assertEqual(row["status"],"FAIL")
            self.assertEqual(row["exit_code"],7)
            self.assertIn("intentional",row["output_tail"])

    def test_isolated_fixture_preserves_prior(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            root=Path(a).resolve()
            temp=Path(b).resolve()
            (root/"work").mkdir()
            (root/"work"/"test.py").write_text("# original fixture source")
            prior=root/"work"/"benchmark.json"
            prior.write_text('{"previous":true}')
            check=Check("fixture","work","python",("test.py",),("test.py",),isolated=True)
            stage_fixture(root,temp,check)
            self.assertFalse((temp/"work"/"benchmark.json").exists())
            def mock(argv,**kw):
                (kw["cwd"]/"benchmark.json").write_text('{"new":true}')
                return subprocess.CompletedProcess(argv,0,"new result in isolated tree")
            row=run_check(check,temp,run=mock)
            self.assertEqual(row["status"],"PASS")
            self.assertEqual(prior.read_text(),'{"previous":true}')
            self.assertEqual((temp/"work"/"benchmark.json").read_text(),'{"new":true}')

    def test_pinned_digest_no_process_and_mismatch_fails(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve()
            (root/"work").mkdir()
            (root/"work"/"evidence.bin").write_bytes(b"verified fixture")
            good=hashlib.sha256(b"verified fixture").hexdigest()
            def never(*args,**kwargs):
                self.fail("digest-only check must not execute subprocess")
            check=Check("digest","work","digest",(good,),("evidence.bin",))
            self.assertEqual(run_check(check,root,run=never)["status"],"PASS")
            bad=Check("digest","work","digest",("0"*64,),("evidence.bin",))
            self.assertEqual(run_check(bad,root,run=never)["status"],"FAIL")

    def test_linked_source_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve()
            (root/"work").mkdir()
            (root/"source.py").write_text("# fixture")
            (root/"work"/"test.py").symlink_to(root/"source.py")
            check=Check("linked","work","python",("test.py",),("test.py",))
            def never(*args,**kwargs):
                self.fail("linked check must not execute")
            self.assertEqual(run_check(check,root,run=never)["status"],"FAIL")


if __name__=="__main__":
    unittest.main()

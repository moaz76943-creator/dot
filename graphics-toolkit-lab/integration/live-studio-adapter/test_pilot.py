"""Negative boundary and exact-source/runtime fixtures; no native invocation."""
import hashlib
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import source_guard as guard
from pilot import execute, root_dir


def row(path,data,mode=0o644):
    return {"path":path,"size":len(data),"mode":"100755" if mode==0o755 else "100644",
            "sha256":hashlib.sha256(data).hexdigest(),
            "blob":hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()}


class PilotBoundary(unittest.TestCase):
    def test_linked_root_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/"target").mkdir();(root/"alias").symlink_to(root/"target")
            with self.assertRaises(ValueError):root_dir(root/"alias")

    def test_existing_output_refused(self):
        with tempfile.TemporaryDirectory(dir="/tmp") as d:
            p=Path(d)
            with self.assertRaisesRegex(ValueError,"new direct"):execute(p,p,p)

    def test_bad_lock_no_command(self):
        with tempfile.TemporaryDirectory(dir="/tmp") as d:
            p=Path(d);(p/"LOCK.json").write_text("not authorized")
            work=p.with_name(p.name+"-pilot")
            with self.assertRaisesRegex(ValueError,"unrecognized pinned studio lock"):
                execute(p,p,work,run=lambda *a,**k:self.fail("unsafe execution"))
            self.assertFalse(work.exists())

    def test_whole_source_guard_precedes_copy_host_and_command(self):
        with tempfile.TemporaryDirectory(dir="/tmp") as d:
            p=Path(d);(p/"injected.py").write_text("unexpected fixture; never execute")
            work=p.with_name(p.name+"-pilot")
            # Only mock the first LOCK check to exercise the whole-inventory
            # boundary. The real reviewed manifest and tree checker still run.
            with patch("pilot.read_source_file",return_value=b"synthetic lock"), \
                 patch("pilot.sha_bytes",return_value=guard.LOCK_SHA), \
                 patch("pilot.copy_exact_source") as copy,patch("pilot.verify_host") as host:
                with self.assertRaisesRegex(ValueError,"unexpected source file"):
                    execute(p,p,work,run=lambda *a,**k:self.fail("unsafe execution"))
                copy.assert_not_called();host.assert_not_called()
            self.assertFalse(work.exists())

    def test_manifest_pinned_origin_and_mutation_refused(self):
        m=guard.load_manifest()
        self.assertEqual((m["commit"],m["files"],m["bytes"]),(guard.COMMIT,264,47235646))
        raw=Path(guard.__file__).with_name("trusted-source-manifest.json").read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),guard.MANIFEST_SHA)
        with self.assertRaisesRegex(ValueError,"unrecognized"):
            guard.manifest_from_bytes(raw+b" ")


class SourceFixtures(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name).resolve()
        self.src=self.root/"src";self.src.mkdir()
        (self.src/"lib").mkdir()
        (self.src/"LOCK.json").write_bytes(b"fixture lock")
        (self.src/"lib"/"untouched.py").write_bytes(b"# fixture")
        self.rows=[row("LOCK.json",b"fixture lock"),row("lib/untouched.py",b"# fixture")]
        for r in self.rows:(self.src/r["path"]).chmod(0o644)

    def tearDown(self):self.tmp.cleanup()

    def test_exact_copy_ignores_only_safe_root_jobs(self):
        (self.src/"jobs"/"safe-output").mkdir(parents=True)
        (self.src/"jobs"/"safe-output"/"raw.mp4").write_bytes(b"not a video, only fixture")
        dst=self.root/"dst"
        self.assertEqual(guard.copy_exact_source(self.src,dst,{"entries":self.rows}),
                         ["LOCK.json","lib/untouched.py"])
        self.assertFalse((dst/"jobs").exists())
        self.assertEqual((dst/"lib"/"untouched.py").read_bytes(),b"# fixture")

    def test_extra_injected_module_rejected_before_any_copy(self):
        (self.src/"injected.py").write_text("# inert fixture")
        dst=self.root/"dst"
        with self.assertRaisesRegex(ValueError,"unexpected source file"):
            guard.copy_exact_source(self.src,dst,{"entries":self.rows})
        self.assertFalse(dst.exists())
        (self.src/"injected.py").unlink()
        (self.src/"lib"/".cache").mkdir()
        (self.src/"lib"/".cache"/"poison.py").write_text("# inert fixture")
        with self.assertRaises(ValueError):guard.inspect_tree(self.src,self.rows)
        self.assertFalse(dst.exists())

    def test_injected_ignored_job_module_or_unknown_data_rejected(self):
        d=self.src/"jobs"/"safe-output";d.mkdir(parents=True)
        p=d/"poison.py";p.write_text("# never copy or import")
        with self.assertRaisesRegex(ValueError,"source-like"):
            guard.inspect_tree(self.src,self.rows)
        p.unlink();(d/"unknown.json").write_text("{}")
        with self.assertRaisesRegex(ValueError,"source-like"):
            guard.inspect_tree(self.src,self.rows)

    def test_missing_or_extra_empty_directory_rejected(self):
        p=self.src/"lib"/"untouched.py";p.unlink()
        with self.assertRaisesRegex(ValueError,"missing source"):
            guard.inspect_tree(self.src,self.rows)
        p.write_bytes(b"# fixture")
        (self.src/"extra").mkdir()
        with self.assertRaisesRegex(ValueError,"unexpected source directory"):
            guard.inspect_tree(self.src,self.rows)

    def test_changed_non_lock_same_size_rejected(self):
        # This file is outside the old LOCK subset in the synthetic fixture.
        (self.src/"lib"/"untouched.py").write_bytes(b"# changed")
        with self.assertRaisesRegex(ValueError,"source byte mismatch"):
            guard.inspect_tree(self.src,self.rows)

    def test_mode_symlink_fifo_rejected(self):
        p=self.src/"lib"/"untouched.py"
        p.chmod(0o755)
        with self.assertRaisesRegex(ValueError,"mode/size"):
            guard.inspect_tree(self.src,self.rows)
        p.unlink();p.symlink_to(self.src/"LOCK.json")
        with self.assertRaisesRegex(ValueError,"symlink/nonregular"):
            guard.inspect_tree(self.src,self.rows)
        p.unlink();os.mkfifo(p)
        with self.assertRaisesRegex(ValueError,"symlink/nonregular"):
            guard.inspect_tree(self.src,self.rows)

    def test_ignored_jobs_nonregular_rejected(self):
        d=self.src/"jobs"/"safe-output";d.mkdir(parents=True)
        (d/"raw.mp4").symlink_to(self.src/"LOCK.json")
        with self.assertRaisesRegex(ValueError,"symlink/nonregular"):
            guard.inspect_tree(self.src,self.rows)


class RuntimeFixtures(unittest.TestCase):
    def test_exact_runtime_and_optional_empty_inert_entries(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();src=root/"runtime";src.mkdir()
            data=b"fixture binary";tar=b"fixture inert archive"
            (src/"chromium").write_bytes(data);(src/"chromium").chmod(0o744)
            (src/"swiftshader.tar").write_bytes(tar);(src/"swiftshader.tar").chmod(0o644)
            (src/"locales").mkdir(mode=0o700)
            expected=hashlib.sha256(data).hexdigest()
            runtime={"chromium":(len(data),0o744,expected)}
            optional=(len(tar),0o644,hashlib.sha256(tar).hexdigest())
            lock=expected+"  chromium\n"
            # Synthetic tiny private fixture; production constants are never caller-supplied.
            with patch.object(guard,"RUNTIME",runtime),patch.object(guard,"OPTIONAL_TAR",optional):
                guard.runtime_inventory(src,lock)
                dst=root/"copied"
                self.assertEqual(guard.copy_exact_runtime(src,dst,lock),["chromium"])
                self.assertEqual(set(p.name for p in dst.iterdir()),{"chromium"})
                (src/"locales"/"injected.js").write_text("# fixture")
                with self.assertRaisesRegex(ValueError,"must stay empty"):
                    guard.runtime_inventory(src,lock)
                (src/"locales"/"injected.js").unlink()
                (src/"extra.so").write_bytes(b"unexpected")
                with self.assertRaisesRegex(ValueError,"unexpected/missing"):
                    guard.runtime_inventory(src,lock)
                (src/"extra.so").unlink()
                (src/"swiftshader.tar").write_bytes(b"changed")
                with self.assertRaisesRegex(ValueError,"mode/size|digest"):
                    guard.runtime_inventory(src,lock)


if __name__=="__main__":unittest.main()

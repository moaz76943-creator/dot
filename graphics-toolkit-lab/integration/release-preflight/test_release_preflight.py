"""Synthetic export/receipt fixtures; no actual release or Git write."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
import subprocess

from audit_clean import trust_pins, fixed_clean_run
from release_preflight import (PreflightError,PROOF_SCHEMA,SCHEMA,blob,sha,canonical,
                               make_manifest,verify_manifest,verify_export,verify_release,
                               closure_from_runner)

COMMIT="a"*40
RUNNER=b'''
CHECKS = (
 Check("test-default","integration","python",("test.py",),("test.py",),isolated=True),
 Check("test-native","performance","python",("native.py",),("native.py",),native=True,isolated=True),
)
FIXED_INPUTS = ("core/scene-contract.json","integration/source.py")
NATIVE_INPUTS = ("core/native.bin",)
GENERATED_EVIDENCE = ("integration/old.json",)
NATIVE_EVIDENCE = ("performance/old.json",)
PROTECTED_PRIOR = GENERATED_EVIDENCE + NATIVE_EVIDENCE + ("core/composition-lab/test-evidence.log",)
def stage_fixture(root, isolated_root, check):
    names=[f"{check.cwd}/{name}" for name in check.files]
    if check.name=="test-default":
        names.extend(FIXED_INPUTS)
    if check.native:
        names.extend(NATIVE_INPUTS)
    for name in names:
        pass
'''


def entries(data):
    return [{"path":p,"mode":"100644","blob":blob(b),"size":len(b),"sha256":sha(b)}
            for p,b in data.items()]


def report(manifest,closure,native):
    refs={r["path"]:r["sha256"] for r in manifest["entries"]}
    key="native" if native else "default"
    expected={p:refs[p] for p in closure[key+"_inputs"]}
    return canonical({"all_pass":True,"input_hashes_stable":True,"production_ready":False,
        "native_segment_requested":native,"quarantine_execution":"NOT_ATTEMPTED",
        "checks":[{"name":n,"status":"PASS","exit_code":0} for n in closure[key+"_checks"]],
        "input_sha256_before":expected,"input_sha256_after":expected})


def proof(manifest,default,native):
    h=manifest["snapshot_sha256"]
    return canonical({"schema":PROOF_SCHEMA,"scope":"EXACT_PUBLIC_CLEAN_EXPORT",
                      "source_commit":manifest["source_commit"],"snapshot_sha256":h,
                      "before_snapshot_sha256":h,"after_snapshot_sha256":h,
                      "clean_export":True,"all_files_unchanged":True,"extra_files_after":0,
                      "default_report_sha256":sha(default),"native_report_sha256":sha(native)})


class TestReleasePreflight(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix="dot-public-preflight-")
        self.root=Path(self.temp.name).resolve()
        self.closure=closure_from_runner(RUNNER)
        self.data={p:b"synthetic fixture bytes "+p.encode() for p in self.closure["required"]}
        self.data["integration/check_all.py"]=RUNNER
        self.manifest=make_manifest(COMMIT,entries(self.data),["CHECKPOINT.json"])
        self.default=report(self.manifest,self.closure,False)
        self.native=report(self.manifest,self.closure,True)
        self.proof=proof(self.manifest,self.default,self.native)
        self.write_data(self.data)

    def tearDown(self):self.temp.cleanup()

    def write_data(self,data):
        for p,b in data.items():
            path=self.root/p;path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(b);path.chmod(0o644)

    def verify(self,manifest=None,committed=None,p=None,d=None,n=None,pin=None):
        m=manifest or self.manifest
        p=self.proof if p is None else p
        return verify_release(manifest=m,committed=committed or self.manifest,clean_root=self.root,
                              proof_bytes=p,default_bytes=self.default if d is None else d,
                              native_bytes=self.native if n is None else n,
                              trusted_proof_sha256=sha(p) if pin is None else pin)

    def test_exact_fixture_receipt(self):
        # Synthetic auditor pin exercises validation only, not evidence of real clean execution.
        self.assertTrue(verify_export(self.root,self.manifest)["verified"])
        r=self.verify()
        self.assertTrue(r["publishable_snapshot_checks"])
        self.assertFalse(r["publication_authorized"])

    def test_missing_ignored_protected_log_exact_tree_detected(self):
        path="core/composition-lab/test-evidence.log"
        (self.root/path).unlink()
        data=dict(self.data);data.pop(path)
        # Git tree and clean extraction both omit ignored log: inventory exact but closure fails.
        # Remove now-empty dirs to simulate a true blob-only extraction.
        (self.root/"core/composition-lab").rmdir()
        bad=make_manifest(COMMIT,entries(data),["CHECKPOINT.json"])
        self.assertTrue(verify_export(self.root,bad)["verified"])
        with self.assertRaisesRegex(PreflightError,"test-evidence.log"):
            self.verify(manifest=bad,committed=bad)

    def test_manifest_omission_or_checkpoint(self):
        data=dict(self.data);data.pop("integration/source.py")
        with self.assertRaisesRegex(PreflightError,"differs"):
            verify_manifest(make_manifest(COMMIT,entries(data)),self.manifest)
        with self.assertRaisesRegex(PreflightError,"checkpoint"):
            make_manifest(COMMIT,entries(dict(self.data,**{"CHECKPOINT.json":b"not public"})))

    def test_export_wrong_content_mode_symlink_and_extra(self):
        p=self.root/"integration/source.py"
        p.write_bytes(b"changed")
        with self.assertRaisesRegex(PreflightError,"blob/mode"):
            verify_export(self.root,self.manifest)
        p.write_bytes(self.data["integration/source.py"]);p.chmod(0o755)
        with self.assertRaisesRegex(PreflightError,"blob/mode"):
            verify_export(self.root,self.manifest)
        p.unlink();p.symlink_to(self.root/"integration/test.py")
        with self.assertRaisesRegex(PreflightError,"symlink"):
            verify_export(self.root,self.manifest)
        p.unlink();p.write_bytes(self.data["integration/source.py"]);p.chmod(0o644)
        (self.root/"CHECKPOINT.json").write_text("not public")
        with self.assertRaisesRegex(PreflightError,"checkpoint"):
            verify_export(self.root,self.manifest)

    def test_stale_snapshot_or_untrusted_receipt_rejected(self):
        d=json.loads(self.proof);d["source_commit"]="b"*40
        with self.assertRaisesRegex(PreflightError,"stale"):
            self.verify(p=canonical(d))
        d=json.loads(self.proof);d["snapshot_sha256"]="0"*64
        with self.assertRaisesRegex(PreflightError,"stale"):
            self.verify(p=canonical(d))
        with self.assertRaisesRegex(PreflightError,"independently pinned"):
            self.verify(pin="0"*64)

    def test_wrong_report_input_or_failed_group(self):
        r=json.loads(self.default);r["input_sha256_before"]["integration/source.py"]="0"*64
        d=canonical(r)
        with self.assertRaisesRegex(PreflightError,"not bound"):
            self.verify(d=d,p=proof(self.manifest,d,self.native))
        r=json.loads(self.native);r["checks"].pop()
        n=canonical(r)
        with self.assertRaisesRegex(PreflightError,"unexpected clean check"):
            self.verify(n=n,p=proof(self.manifest,self.default,n))

    def test_static_stage_closure_missing_or_unreviewed(self):
        bad=RUNNER.replace(b"names.extend(FIXED_INPUTS)",b'names.extend(("ignored/missing.lock",))')
        with self.assertRaisesRegex(PreflightError,"stage.*closure|staged fixture"):
            closure_from_runner(bad)
        with self.assertRaisesRegex(PreflightError,"unreviewed"):
            closure_from_runner(RUNNER.replace(b'names=[f"{check.cwd}/{name}" for name in check.files]',b'names=[]'))

    def test_auditor_refuses_wrong_snapshot_runner_and_fixed_command(self):
        runner_sha=next(r["sha256"] for r in self.manifest["entries"] if r["path"]=="integration/check_all.py")
        with self.assertRaisesRegex(PreflightError,"unreviewed public snapshot"):
            trust_pins(self.manifest,"0"*64,runner_sha)
        with self.assertRaisesRegex(PreflightError,"unreviewed fixed runner"):
            trust_pins(self.manifest,self.manifest["snapshot_sha256"],"0"*64)
        trust_pins(self.manifest,self.manifest["snapshot_sha256"],runner_sha)
        def mock(argv,**kw):
            self.assertEqual(argv[1:],["-B","integration/check_all.py","--native"])
            self.assertEqual(kw["cwd"],self.root)
            self.assertNotIn("NODE_OPTIONS",kw["env"])
            return subprocess.CompletedProcess(argv,0,b"raw fixture report",b"")
        self.assertEqual(fixed_clean_run(self.root,True,run=mock),b"raw fixture report")
        def fail(argv,**kw):return subprocess.CompletedProcess(argv,1,b"fake pass",b"failed")
        with self.assertRaisesRegex(PreflightError,"subprocess failed"):
            fixed_clean_run(self.root,False,run=fail)

    def test_receipt_after_mutation_and_extra_file_rejected(self):
        d=json.loads(self.proof);d["all_files_unchanged"]=False
        with self.assertRaisesRegex(PreflightError,"stale"):
            self.verify(p=canonical(d))
        d=json.loads(self.proof);d["extra_files_after"]=1
        with self.assertRaisesRegex(PreflightError,"stale"):
            self.verify(p=canonical(d))

if __name__=="__main__":unittest.main()

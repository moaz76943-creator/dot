import copy
import json
import multiprocessing as mp
import os
from pathlib import Path
import shutil
import signal
import stat
import threading
import unittest
import atomic_fixture
from atomic_fixture import Fixture, Held, admission, now_ms, digest, canonical, STATE

def key(s):return digest({"synthetic":s})
def sample():
    v={"workers":4,"cpu":8,"ram_mib":4096,"disk_mib":8192}
    return {"observed_ms":now_ms(),"max_age_ms":5000,"limit":v,"available":dict(v),
            "reserve":{"workers":0,"cpu":0,"ram_mib":0,"disk_mib":0}}

def request(j):
    return {"job":"fixture-"+j,"content_key":key("same synthetic content"),
            "lease_sha":key("lease-"+j),"attempt":1,"priority":50,
            "resources":{"workers":1,"cpu":1,"ram_mib":64,"disk_mib":64}}

def proposal(f,s,r):
    return admission.propose(f.read(),s,r,now_ms=now_ms())

def worker(root,s,r,p,barrier,results):
    barrier.wait(timeout=5)
    try:results.put(Fixture(root).commit(p,s,r))
    except Held as e:results.put({"status":"HOLD","reason":str(e),"dispatch_authorized":False})

def crash_worker(root,s,r,p,phase,ready):
    """Instrument only this controlled child, never the implementation API."""
    real_replace=os.replace;real_fsync=os.fsync
    renamed=False

    def stop_here():
        ready.send(phase)
        # Parent owns this fixture child and kills after exact boundary signal;
        # fail rather than silently resume if the parent never responds.
        threading.Event().wait(12)
        raise AssertionError("parent failed to stop fixture child")

    def replace_at_boundary(src,dst,*args,**kwargs):
        nonlocal renamed
        if dst==STATE and phase=="before_replace":
            stop_here()
        result=real_replace(src,dst,*args,**kwargs)
        if dst==STATE:renamed=True
        return result

    def sync_at_boundary(fd):
        result=real_fsync(fd)
        if renamed and phase=="after_commit" and stat.S_ISDIR(os.fstat(fd).st_mode):
            stop_here()
        return result

    # A forked child inherits the module; patch is process-local and restored
    # if the child exits normally with an error.
    atomic_fixture.os.replace=replace_at_boundary
    atomic_fixture.os.fsync=sync_at_boundary
    try:
        Fixture(root).commit(p,s,r)
        raise AssertionError("expected boundary was not observed")
    finally:
        atomic_fixture.os.replace=real_replace
        atomic_fixture.os.fsync=real_fsync
        ready.close()

def contention(f):
    ctx=mp.get_context("fork")
    s=sample();a,b=[request("A")],[request("B")]
    pa,pb=proposal(f,s,a),proposal(f,s,b)
    q=ctx.Queue();barrier=ctx.Barrier(2)
    ps=[ctx.Process(target=worker,args=(f.root,s,r,p,barrier,q)) for r,p in ((a,pa),(b,pb))]
    for p in ps:p.start()
    try:
        for p in ps:p.join(8)
        assert all(not p.is_alive() and p.exitcode==0 for p in ps)
        out=[q.get(timeout=2),q.get(timeout=2)]
    finally:
        for p in ps:
            if p.is_alive():p.kill();p.join()
        q.close()
    state=f.read()
    assert sorted(x["status"] for x in out)==["FIXTURE_COMMITTED","HOLD"]
    assert state["revision"]==1 and len(state["leases"])==1
    assert state["leases"][0]["content_key"]==a[0]["content_key"]
    assert (f.root/STATE).read_bytes()==canonical(state)
    return {"independent_processes":2,"results":sorted(x["status"] for x in out),
            "revision":state["revision"],"unique_content_leases":len(state["leases"]),
            "state_sha256":digest(state),"canonical_bytes":True,"synthetic_only":True}

def crashed(f,phase):
    ctx=mp.get_context("fork");s=sample();r=[request("A")];p=proposal(f,s,r)
    parent_pipe,child_pipe=ctx.Pipe(duplex=False)
    child=ctx.Process(target=crash_worker,args=(f.root,s,r,p,phase,child_pipe))
    child.start();child_pipe.close()
    try:
        assert parent_pipe.poll(8), "fixture child did not reach persistence boundary"
        assert parent_pipe.recv()==phase and child.is_alive()
        child.kill()  # Only the process created and owned by this harness.
        child.join(8)
        assert child.exitcode==-signal.SIGKILL
    finally:
        if child.is_alive():child.kill();child.join()
        parent_pipe.close()
    state=f.read()
    assert (f.root/STATE).read_bytes()==canonical(state)
    expected=0 if phase=="before_replace" else 1
    assert state["revision"]==expected and len(state["leases"])==expected
    orphan_before=len(list(f.root.glob(".snapshot-*")))
    f.cleanup_orphan_staging()
    assert not list(f.root.glob(".snapshot-*"))
    # Recover a before-replace failure from the same exact fresh proposal;
    # after-commit stale resend must never create another lease.
    if phase=="before_replace":
        assert f.commit(p,s,r)["persisted"] is True
    else:
        try:f.commit(p,s,r)
        except Held:pass
        else:raise AssertionError("post-commit duplicate was accepted")
    final=f.read();assert len(final["leases"])==1 and final["revision"]==1
    return {"phase":phase,"child_killed":True,"revision_at_recovery":state["revision"],
            "leases_at_recovery":len(state["leases"]),"canonical_state_valid":True,
            "orphan_staging_before_cleanup":orphan_before,
            "orphan_staging_after_cleanup":0,"final_revision":1,"final_unique_leases":1,
            "final_sha256":digest(final),"synthetic_only":True}

class ActualAtomic(unittest.TestCase):
    def setUp(self):
        self.f=Fixture.create()
        self.addCleanup(shutil.rmtree,self.f.root)
    def test_two_workers_exactly_one(self):
        self.assertEqual(contention(self.f)["unique_content_leases"],1)
    def test_killed_before_replace(self):
        self.assertEqual(crashed(self.f,"before_replace")["revision_at_recovery"],0)
    def test_killed_after_commit(self):
        self.assertEqual(crashed(self.f,"after_commit")["revision_at_recovery"],1)
    def test_stale_sample_no_write(self):
        s=sample();r=[request("A")];p=proposal(self.f,s,r)
        s2=copy.deepcopy(s);s2["observed_ms"]-=6000
        with self.assertRaises(Held):self.f.commit(p,s2,r)
        self.assertEqual(self.f.read()["revision"],0)
    def test_expired_original_sample(self):
        s=sample();s["observed_ms"]-=10;s["max_age_ms"]=1;r=[request("A")]
        p=proposal(self.f,s,r)
        with self.assertRaises(Held):self.f.commit(p,s,r)
        self.assertEqual(self.f.read()["revision"],0)
    def test_stale_revision_and_fabricated_flag(self):
        s=sample();r=[request("A")];p=proposal(self.f,s,r)
        for key,value in (("expected_revision",1),("dispatch_authorized",True)):
            wrong=dict(p,**{key:value})
            with self.assertRaises(Held):self.f.commit(wrong,s,r)
        self.assertEqual(self.f.read()["revision"],0)
    def test_noop_same_existing(self):
        s=sample();r=[request("A")];p=proposal(self.f,s,r);self.f.commit(p,s,r)
        same=proposal(self.f,s,r)
        result=self.f.commit(same,s,r)
        self.assertEqual(result["status"],"NO_NEW_LEASE");self.assertFalse(result["dispatch_authorized"])
        self.assertEqual(self.f.read()["revision"],1)
    def test_unknown_stored_state(self):
        s=sample();r=[request("A")];self.f.commit(proposal(self.f,s,r),s,r)
        j=self.f.read();j["leases"][0]["state"]="unknown"
        (self.f.root/STATE).write_bytes(canonical(j))
        with self.assertRaises(Held):self.f.read()
    def test_linked_state_fails(self):
        p=self.f.root/STATE;t=self.f.root/"fake";p.rename(t);p.symlink_to(t)
        with self.assertRaises(OSError):self.f.read()
    def test_production_interface_has_no_crash_hook(self):
        s=sample();r=[request("A")];p=proposal(self.f,s,r)
        with self.assertRaises(TypeError):
            self.f.commit(p,s,r,_fixture_crash="before_replace")
        self.assertEqual(self.f.read()["revision"],0)
    def test_nonfixture_directory_refused(self):
        with self.assertRaises(Held):Fixture(Path("/tmp"))

if __name__=="__main__":unittest.main()

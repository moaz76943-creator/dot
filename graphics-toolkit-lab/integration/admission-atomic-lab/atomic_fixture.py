"""Synthetic private admission CAS persistence. Not a live scheduler/ledger (MIT)."""
from __future__ import annotations

import contextlib
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import stat
import tempfile
import time

ADMISSION_SHA = "b746c90c1bc1cdeea938433923ffbea14adbea84f4d19f939fadb9aeb121cd46"
SOURCE=Path(__file__).resolve().parents[1]/"admission-lab/admission.py"
STATE="snapshot.json"
LOCK="snapshot.lock"
MARKER="fixture-marker.json"
MAX_STATE=1<<20
PREFIX="dot-admission-cas-"
FLAGS=os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK

def sha(file):
    with file.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

if not SOURCE.is_file() or SOURCE.resolve(strict=True)!=SOURCE or sha(SOURCE)!=ADMISSION_SHA:
    raise ValueError("pinned admission source refused")
spec=importlib.util.spec_from_file_location("fixed_admission_fixture",SOURCE)
admission=importlib.util.module_from_spec(spec)
spec.loader.exec_module(admission)
if sha(SOURCE)!=ADMISSION_SHA:raise ValueError("source changed on import")

Held=admission.Held
need=admission.need
digest=admission.digest

def now_ms():
    return time.monotonic_ns()//1_000_000

def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False).encode()+b"\n"

def parse(raw):
    def pairs(items):
        out={}
        for k,v in items:
            need(k not in out,"duplicate JSON key")
            out[k]=v
        return out
    try:return json.loads(raw,object_pairs_hook=pairs,
                          parse_constant=lambda _:(_ for _ in ()).throw(Held("nonfinite")))
    except (ValueError,UnicodeError,RecursionError) as e:raise Held("bad snapshot data") from e

def state_schema(s):
    admission.fields(s,{"revision","leases"})
    admission.integer(s["revision"],0,2**53-2)
    for row in admission.rows(s["leases"]):admission.entry(row,request=False)
    for key in ("job","content_key","lease_sha"):
        need(len({r[key] for r in s["leases"]})==len(s["leases"]),"duplicate stored lease identity")

class Fixture:
    """Only caller-owned direct private /tmp directory; never used on real ledger."""
    def __init__(self,root):
        p=Path(root).absolute()
        need(p.parent==Path("/tmp") and p.name.startswith(PREFIX) and p.resolve(strict=True)==p,
             "synthetic fixture directory required")
        s=p.lstat()
        need(stat.S_ISDIR(s.st_mode) and stat.S_IMODE(s.st_mode)==0o700 and s.st_uid==os.getuid(),
             "private fixture directory required")
        marker=p/MARKER
        need(marker.resolve(strict=True)==marker,"linked fixture marker")
        with os.fdopen(os.open(marker,FLAGS),"rb") as f:
            ms=os.fstat(f.fileno())
            need(stat.S_ISREG(ms.st_mode) and stat.S_IMODE(ms.st_mode)==0o600
                 and ms.st_uid==os.getuid() and ms.st_nlink==1 and ms.st_size<256,
                 "invalid fixture marker")
            identity=parse(f.read(256))
        admission.fields(identity,{"scope","creator_pid"})
        need(identity["scope"]=="SYNTHETIC_FIXTURE_ONLY" and type(identity["creator_pid"]) is int
             and identity["creator_pid"]>0,"not an owned synthetic fixture marker")
        self.creator_pid=identity["creator_pid"]
        self.root=p

    @classmethod
    def create(cls):
        p=Path(tempfile.mkdtemp(prefix=PREFIX,dir="/tmp"))
        fd=os.open(p/MARKER,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
        with os.fdopen(fd,"wb") as marker:
            marker.write(canonical({"scope":"SYNTHETIC_FIXTURE_ONLY","creator_pid":os.getpid()}))
            marker.flush();os.fsync(marker.fileno())
        f=cls(p)
        with f.locked() as fd:
            need(not (p/STATE).exists(),"fixture already initialized")
            f._persist(fd,{"revision":0,"leases":[]})
        return f

    @contextlib.contextmanager
    def locked(self):
        fd=os.open(self.root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
        lock=None
        try:
            lock=os.open(LOCK,os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW|os.O_NONBLOCK,0o600,dir_fd=fd)
            s=os.fstat(lock)
            need(stat.S_ISREG(s.st_mode) and stat.S_IMODE(s.st_mode)==0o600
                 and s.st_uid==os.getuid() and s.st_nlink==1 and s.st_size==0,
                 "nonregular fixture lock")
            fcntl.flock(lock,fcntl.LOCK_EX)
            yield fd
        finally:
            if lock is not None:os.close(lock)
            os.close(fd)

    def _read(self,fd):
        sfd=os.open(STATE,FLAGS,dir_fd=fd)
        with os.fdopen(sfd,"rb") as f:
            s=os.fstat(f.fileno())
            need(stat.S_ISREG(s.st_mode) and stat.S_IMODE(s.st_mode)==0o600
                 and s.st_uid==os.getuid() and s.st_nlink==1 and s.st_size<=MAX_STATE,
                 "nonregular fixture state")
            raw=f.read(MAX_STATE+1)
            need(len(raw)<=MAX_STATE and len(raw)==s.st_size,"state size changed")
        state=parse(raw);state_schema(state)
        need(raw==canonical(state),"noncanonical stored state")
        return state

    def read(self):
        with self.locked() as fd:return self._read(fd)

    def _persist(self,fd,state):
        """Canonical atomic snapshot write; no fault-injection/termination inputs."""
        state_schema(state);raw=canonical(state)
        need(len(raw)<=MAX_STATE,"state byte bound")
        tfd,name=tempfile.mkstemp(prefix=".snapshot-",dir=self.root)
        tmp=Path(name).name
        try:
            with os.fdopen(tfd,"wb") as f:
                f.write(raw);f.flush();os.fsync(f.fileno())
            os.replace(tmp,STATE,src_dir_fd=fd,dst_dir_fd=fd)
            os.fsync(fd)
        finally:
            try:os.unlink(tmp,dir_fd=fd)
            except FileNotFoundError:pass

    def commit(self,proposal,sample,requests):
        """Actual locked CAS on synthetic file only; never authorizes dispatch."""
        with self.locked() as fd:
            current=self._read(fd)
            need(type(proposal) is dict and proposal.get("snapshot_sha256")==digest(current)
                 and proposal.get("expected_revision")==current["revision"],
                 "stale fixture snapshot digest")
            # The pinned pure function checks sample/request/time and exact revision.
            result=admission.compare_and_swap(current,sample,requests,proposal,now_ms=now_ms())
            nxt=result["next_snapshot"]
            if nxt==current:
                return {"status":"NO_NEW_LEASE","persisted":False,"dispatch_authorized":False,
                        "revision":current["revision"],"snapshot_sha256":digest(current),"fixture_only":True}
            need(nxt["revision"]==current["revision"]+1,"CAS revision mismatch")
            self._persist(fd,nxt)
            actual=self._read(fd)
            need(actual==nxt,"post-commit state mismatch")
            return {"status":"FIXTURE_COMMITTED","persisted":True,"dispatch_authorized":False,
                    "revision":actual["revision"],"snapshot_sha256":digest(actual),"fixture_only":True}

    def cleanup_orphan_staging(self):
        """Only own interrupted fixture's regular .snapshot-* staging bytes."""
        with self.locked() as fd:
            for p in self.root.iterdir():
                if not re.fullmatch(r"\.snapshot-[A-Za-z0-9_-]+",p.name):continue
                s=p.lstat()
                need(stat.S_ISREG(s.st_mode) and stat.S_IMODE(s.st_mode)==0o600
                     and s.st_uid==os.getuid() and s.st_nlink==1,"unsafe orphan staging entry")
                os.unlink(p.name,dir_fd=fd)
            os.fsync(fd)

"""Trusted local adapter: content cache -> immutable proof -> work-budget plan (MIT)."""
from __future__ import annotations

import contextlib
import copy
import fcntl
import functools
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
import time
from fractions import Fraction

LAB = Path(__file__).resolve().parents[2]
# Fixed checked original modules only, not paths or imports supplied by requests.
sys.path.insert(0, str(LAB / "performance"))
sys.path.insert(0, str(LAB / "integration" / "work-budget-lab"))
import shot_cache
import work_budget

HASH = re.compile(r"[0-9a-f]{64}\Z")
QUALIFIERS = {"renderer","clock_mode","frame_origin","seed","scene_state_sha256",
              "closure_evidence_sha256","timing_evidence_sha256","independent_local_clock"}
PROOF_FIELDS = {"key","input_sha256","output_sha256","bytes","receipt_sha256","metadata","scope"}
RECEIPT_FIELDS = {"key","inputs","output_sha256","bytes","metadata","scope"}


class Held(ValueError):
    pass


def require(ok, message):
    if not ok:
        raise Held(message)


def valid_sha(value):
    return type(value) is str and HASH.fullmatch(value) is not None


def sha(data):
    return hashlib.sha256(data).hexdigest()


def file_hash(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def regular(path):
    require(path.exists() and path.resolve(strict=True)==path and path.is_file()
            and stat.S_ISREG(path.lstat().st_mode),"HOLD_NONREGULAR_OR_SYMLINK")
    return path


def local_dir(path):
    p=Path(path).absolute()
    require(p.is_dir() and p.resolve(strict=True)==p,"HOLD_NONLOCAL_OR_LINKED_DIRECTORY")
    return p


def read_json(path):
    require(regular(path).stat().st_size<2**20,"HOLD_RECEIPT_OVERSIZE")
    return work_budget.loads(path.read_bytes())


def request_key(root,*,dependencies,runtime_files,spec,qualifiers,declared_complete):
    """Source closure comes from caller-reviewed immutable source tree; no graph discovery."""
    require(type(qualifiers) is dict and set(qualifiers)==QUALIFIERS,"HOLD_QUALIFIER_SCHEMA")
    require(qualifiers["renderer"]=="primary","HOLD_UNQUALIFIED_ROUTE")
    require(type(qualifiers["seed"]) is int and 0<=qualifiers["seed"]<2**32,"HOLD_INVALID_SEED")
    require(type(qualifiers["frame_origin"]) is int and 0<=qualifiers["frame_origin"]<=1800,
            "HOLD_INVALID_FRAME_ORIGIN")
    for field in ("scene_state_sha256","closure_evidence_sha256","timing_evidence_sha256"):
        require(valid_sha(qualifiers[field]),"HOLD_MISSING_CLOSURE_EVIDENCE")
    mode=qualifiers["clock_mode"]
    require(type(mode) is str and mode in ("shot_local","absolute"),"HOLD_INVALID_CLOCK")
    independent=qualifiers["independent_local_clock"]
    require(type(independent) is bool,"HOLD_CLOCK_ATTESTATION_REQUIRED")
    if mode=="shot_local":
        require(independent and qualifiers["frame_origin"]==0,"HOLD_UNPROVEN_SHOT_LOCAL_CLOCK")
    else:
        require(not independent,"HOLD_ABSOLUTE_CLOCK_CONTRACT")
    _,inputs=shot_cache.fingerprint(root,dependencies=dependencies,runtime_files=runtime_files,
                                   spec=copy.deepcopy(spec),declared_complete=declared_complete)
    inputs["adapter_qualifiers"]=copy.deepcopy(qualifiers)
    return sha(shot_cache.stable(inputs)),inputs


def strict_probe(path,spec):
    # The original cache's structural check remains in place; independently
    # force the local MOV demuxer and forbid external references in this adapter.
    result=subprocess.check_output(["ffprobe","-v","error","-protocol_whitelist","file","-f","mov",
                                    "-enable_drefs","0","-use_absolute_path","0",
                                    "-count_frames","-show_streams","-of","json","-i",str(regular(path))],
                                   text=True,timeout=20)
    streams=json.loads(result)["streams"]
    require(len(streams)==1 and streams[0]["codec_type"]=="video","HOLD_EXPECTED_SILENT_VIDEO")
    s=streams[0]
    metadata={"width":s["width"],"height":s["height"],"codec":s["codec_name"],
              "pix_fmt":s["pix_fmt"],"frames":int(s["nb_read_frames"]),
              "fps":str(Fraction(s["avg_frame_rate"]))}
    expected={k:spec[k] for k in metadata}
    expected["fps"]=str(Fraction(expected["fps"]))
    require(metadata==expected,"HOLD_OUTPUT_FORMAT_MISMATCH")
    return metadata


class ProofStore:
    """Caller owns two trusted local roots; proof journal separately protected."""
    def __init__(self,cache,proofs):
        self.cache=local_dir(cache)
        self.proofs=local_dir(proofs)
        require(self.cache!=self.proofs and not self.proofs.is_relative_to(self.cache)
                and not self.cache.is_relative_to(self.proofs),"HOLD_SEPARATE_PROOF_ROOT_REQUIRED")

    @contextlib.contextmanager
    def locked(self,key):
        require(valid_sha(key),"HOLD_INVALID_CONTENT_KEY")
        entry=self.cache/key
        entry.mkdir(exist_ok=True)
        local_dir(entry)
        lock=entry/"adapter.lock"
        fd=os.open(lock,os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW|os.O_NONBLOCK,0o600)
        try:
            require(stat.S_ISREG(os.fstat(fd).st_mode),"HOLD_INVALID_LOCK")
            fcntl.flock(fd,fcntl.LOCK_EX)
            yield entry
        finally:
            os.close(fd)

    def proof_path(self,key):
        require(valid_sha(key),"HOLD_INVALID_CONTENT_KEY")
        return self.proofs/(key+".json")

    def create_proof(self,key,proof):
        path=self.proof_path(key)
        with tempfile.NamedTemporaryFile(dir=self.proofs,delete=False,mode="wb") as f:
            tmp=Path(f.name)
            try:
                f.write(shot_cache.stable(proof));f.flush();os.fsync(f.fileno())
                os.link(tmp,path) # never replace an existing independent proof
            finally:
                tmp.unlink(missing_ok=True)

    def _verify(self,entry,key,inputs,proof):
        receipt_path=regular(entry/"receipt.json")
        video=regular(entry/"shot.mp4")
        r=read_json(receipt_path)
        require(type(r) is dict and set(r)==RECEIPT_FIELDS,"HOLD_CACHE_RECEIPT_SCHEMA")
        require(r["key"]==key and r["inputs"]==inputs and r["scope"]=="MECHANICAL_ONLY",
                "HOLD_CACHE_INPUT_OR_SCOPE_MISMATCH")
        output=file_hash(video)
        byte_count=video.stat().st_size
        require(output==r["output_sha256"] and byte_count==r["bytes"],"HOLD_CACHE_OUTPUT_CHANGED")
        receipt_sha=file_hash(receipt_path)
        if proof is not None:
            require(type(proof) is dict and set(proof)==PROOF_FIELDS,"HOLD_PROOF_SCHEMA")
            require(proof["key"]==key and proof["input_sha256"]==key and proof["output_sha256"]==output
                    and proof["bytes"]==byte_count and proof["receipt_sha256"]==receipt_sha
                    and proof["scope"]=="VERIFIED_IMMUTABLE_MECHANICAL_ONLY","HOLD_PROOF_MISMATCH")
        observed=strict_probe(video,inputs["spec"])
        require(observed==r["metadata"] and file_hash(video)==output and file_hash(receipt_path)==receipt_sha,
                "HOLD_OUTPUT_OR_RECEIPT_CHANGED_DURING_CHECK")
        expected={"key":key,"input_sha256":key,"output_sha256":output,"bytes":byte_count,
                  "receipt_sha256":receipt_sha,"metadata":observed,
                  "scope":"VERIFIED_IMMUTABLE_MECHANICAL_ONLY"}
        require(proof is None or proof==expected,"HOLD_PROOF_METADATA_MISMATCH")
        return expected

    def _inspect(self,entry,key,inputs):
        path=self.proof_path(key)
        present=[os.path.lexists(entry/n) for n in ("shot.mp4","receipt.json")]
        proof_present=os.path.lexists(path)
        if not any(present) and not proof_present:return {"state":"COLD","proof":None}
        if not all(present) or not proof_present:
            return {"state":"HOLD_INCOMPLETE_OR_UNVERIFIED_OBJECT","proof":None}
        try:
            proof=self._verify(entry,key,inputs,read_json(path))
            return {"state":"VERIFIED_CACHE","proof":proof}
        except (Held,OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError):
            return {"state":"HOLD_RECEIPT_OR_OUTPUT_TAMPERED","proof":None}

    def inspect(self,key,inputs):
        require(key==sha(shot_cache.stable(inputs)),"HOLD_CONTENT_KEY_MISMATCH")
        with self.locked(key) as entry:return self._inspect(entry,key,inputs)

    def resolve(self,recompute,trusted_render):
        """Only a trusted callback can render on cold miss. No command from JSON."""
        started=time.monotonic()
        key,inputs=recompute()
        with self.locked(key) as entry:
            require(recompute()==(key,inputs),"HOLD_SOURCE_CHANGED")
            status=self._inspect(entry,key,inputs)
            if status["state"]=="VERIFIED_CACHE":
                require(recompute()==(key,inputs),"HOLD_SOURCE_CHANGED")
                return dict(status,seconds=time.monotonic()-started)
            if status["state"]!="COLD":
                return dict(status,seconds=time.monotonic()-started)
            # Reject preexisting nonregular lock before invoking the trusted cache.
            if os.path.lexists(entry/"lock"):regular(entry/"lock")
            _,result=shot_cache.render_cached(self.cache,key,inputs,trusted_render,recompute=recompute)
            require(result["state"]=="RENDERED","HOLD_UNEXPECTED_CACHE_RESULT")
            require(recompute()==(key,inputs),"HOLD_SOURCE_CHANGED")
            proof=self._verify(entry,key,inputs,None)
            require(recompute()==(key,inputs),"HOLD_SOURCE_CHANGED")
            self.create_proof(key,proof)
            return {"state":"RENDERED_AND_VERIFIED","proof":proof,"seconds":time.monotonic()-started}


def adapt_plan(plan,bindings,store):
    """Preserve task timeline; actual cache proofs replace any speculative cache entries."""
    jobs,_,active,_,receipts,verified=work_budget.validate(plan)
    require(not receipts and not verified,"HOLD_EXTERNAL_CACHE_ASSERTIONS_NOT_ACCEPTED")
    require(type(bindings) is dict and set(bindings)=={n for n,t in jobs.items() if t["renderer"]=="primary"},
            "HOLD_BINDING_CLOSURE")
    copy_plan=copy.deepcopy(plan)
    planned={t["id"]:t for t in copy_plan["tasks"]}
    groups={};fingerprints={};gates=[]
    for name,t in jobs.items():
        if t["renderer"]!="primary":
            gates.append({"id":name,"state":"HOLD_UNQUALIFIED_ROUTE"})
            continue
        key,inputs=bindings[name]() # trusted callable, never data-derived code
        q=inputs["adapter_qualifiers"]
        require(key==sha(shot_cache.stable(inputs)) and key==t["input_sha256"] and inputs["spec"]["fps"]==30
                and inputs["spec"]["frames"]==t["end_frame"]-t["start_frame"],
                "HOLD_TIMELINE_OR_INPUT_MISMATCH")
        require(q["clock_mode"]=="shot_local" or q["frame_origin"]==t["start_frame"],
                "HOLD_ABSOLUTE_CLOCK_MISMATCH")
        groups.setdefault(key,[]).append(name)
        fingerprints[key]=inputs
    @functools.lru_cache(maxsize=80)
    def descendants(name):
        found=set()
        for d in jobs[name]["deps"]:
            found.add(d);found.update(descendants(d))
        return found
    for key,names in groups.items():
        inputs=fingerprints[key]
        status=store.inspect(key,inputs)
        if status["state"]=="VERIFIED_CACHE":
            proof=status["proof"]
            for name in names:
                copy_plan["cache_receipts"].append({"id":name,"input_sha256":key,
                                                     "output_sha256":proof["output_sha256"]})
                copy_plan["verified_outputs"][name]=proof["output_sha256"]
                gates.append({"id":name,"key":key,"state":"VERIFIED_OBJECT_AVAILABLE"})
        elif status["state"]=="COLD":
            matching_active=[n for n in names if n in active and active[n]["input_sha256"]==key]
            independent=[n for n in names if not (descendants(n)&set(names)) and n not in active]
            ordered=sorted(independent,key=lambda n:(jobs[n]["cost"] is None,jobs[n]["start_frame"],n))
            owner=(matching_active or ordered or names)[0]
            for name in names:
                if name==owner:
                    gates.append({"id":name,"key":key,"state":"COLD_OWNER_OR_CONTINUATION"})
                else:
                    planned[name]["cost"]=None
                    if name in active:
                        # Optimizer must preserve reservation but not forecast a usable
                        # active alias result before the single-flight owner proof.
                        planned[name]["renderer"]="receipt-hold"
                    gates.append({"id":name,"key":key,"state":"WAIT_SINGLE_FLIGHT_OWNER","owner":owner})
        else:
            for name in names:
                planned[name]["cost"]=None
                if name in active:
                    # Internal optimizer quarantine sentinel, not a renderer request.
                    # Continue actual worker reservation, but block dependent forecasts.
                    planned[name]["renderer"]="receipt-hold"
                gates.append({"id":name,"key":key,"state":status["state"]})
    # Recheck source closures after reading content proofs, before exposing planning result.
    for name in bindings:
        key,inputs=bindings[name]()
        require(key==jobs[name]["input_sha256"] and inputs==fingerprints[key],"HOLD_SOURCE_CHANGED")
    return {"scope":"LOCAL_MECHANICAL_RECEIPT_PLAN_ONLY","receipt_gates":gates,
            "optimizer":work_budget.optimize(copy_plan),"launch_authorized":False}

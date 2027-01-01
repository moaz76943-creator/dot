"""Deterministic bounded CPU lab work-plan optimizer. No actual execution (MIT)."""
from __future__ import annotations

import hashlib
import json
import math
import re

MAX_TASKS = 80
MAX_JSON = 1 << 20
MAX_SECONDS = 3600.0
HASH = re.compile(r"[0-9a-f]{64}\Z")
ID = re.compile(r"[A-Za-z][A-Za-z0-9_.-]{0,63}\Z")
RES = ("workers","cpu","browser","memory_mb","expensive")
ROOT_FIELDS = {"fps","total_frames","tasks","budget","active","external_active","cache_receipts","verified_outputs"}
TASK_FIELDS = {"id","start_frame","end_frame","deps","renderer","input_sha256","cost","resources"}
COST_FIELDS = {"seconds","evidence_sha256","scope"}
ACTIVE_FIELDS = {"id","input_sha256","remaining_seconds","resources"}
EXTERNAL_FIELDS = {"id","remaining_seconds","resources"}
CACHE_FIELDS = {"id","input_sha256","output_sha256"}


class PlanError(ValueError):
    pass


def require(ok, message):
    if not ok:
        raise PlanError(message)


def _pairs(pairs):
    d = {}
    for k,v in pairs:
        require(k not in d,"duplicate JSON member")
        d[k]=v
    return d


def _constant(_):
    raise PlanError("nonfinite JSON")


def loads(payload):
    require(type(payload) in (str,bytes) and len(payload)<=MAX_JSON,"bounded JSON required")
    if type(payload) is str:
        require(len(payload.encode("utf-8"))<=MAX_JSON,"JSON byte bound")
    try:
        return json.loads(payload,object_pairs_hook=_pairs,parse_constant=_constant)
    except (ValueError,UnicodeError,RecursionError) as exc:
        raise PlanError("invalid JSON") from exc


def fields(obj, keys, name):
    require(type(obj) is dict and set(obj)==set(keys),f"{name}: exact fields required")


def token(s):
    require(type(s) is str and ID.fullmatch(s) is not None,"invalid task ID")
    return s


def sha(s):
    require(type(s) is str and HASH.fullmatch(s) is not None,"invalid SHA256")
    return s


def array(obj, name, min_=0):
    require(type(obj) is list and min_<=len(obj)<=MAX_TASKS,f"{name}: array limit")
    return obj


def seconds(value, name, allow_zero=False):
    require(type(value) in (float,int) and 0<=value<=MAX_SECONDS and math.isfinite(value)
            and (value>0 or allow_zero),f"{name}: invalid seconds")
    return float(value)


def resources(obj, budget=False):
    fields(obj,RES,"resources")
    ceiling = {"workers":16,"cpu":128,"browser":16,"memory_mb":262144,"expensive":16}
    for k in RES:
        require(type(obj[k]) is int and 0<=obj[k]<=ceiling[k],f"resource {k} outside bounds")
    require(obj["workers"]>=1 and obj["cpu"]>=1 and obj["memory_mb"]>=1,"positive worker/CPU/memory required")
    if not budget:
        require(obj["workers"]==1 and obj["expensive"]<=1,"one shot per worker; expense flag 0/1")
    return dict(obj)


def add(a,b):
    return {k:a[k]+b[k] for k in RES}


def fits(used,request,budget):
    return all(used[k]+request[k]<=budget[k] for k in RES)


def zero():
    return dict.fromkeys(RES,0)


def validate(plan):
    fields(plan,ROOT_FIELDS,"plan")
    require(type(plan["fps"]) is int and plan["fps"]==30,"30fps contract")
    total=plan["total_frames"]
    require(type(total) is int and 1<=total<=1800,"total frame count")
    budget=resources(plan["budget"],True)
    jobs={}
    cursor=0
    for t in array(plan["tasks"],"tasks",1):
        fields(t,TASK_FIELDS,"task")
        name=token(t["id"])
        require(name not in jobs,"duplicate task")
        start,end=t["start_frame"],t["end_frame"]
        require(type(start) is int and type(end) is int and start==cursor and start<end<=total,
                "gap, overlap, nonpositive or out-of-range interval")
        cursor=end
        deps=[token(x) for x in array(t["deps"],"dependencies")]
        require(len(deps)==len(set(deps)) and name not in deps,"duplicate or self dependency")
        token(t["renderer"]); sha(t["input_sha256"])
        c=t["cost"]
        if c is not None:
            fields(c,COST_FIELDS,"cost")
            seconds(c["seconds"],"cost");sha(c["evidence_sha256"])
            require(type(c["scope"]) is str and c["scope"] in ("observed_fixture","observed_shot"),
                    "unknown measurement scope")
        resources(t["resources"])
        jobs[name]=t
    require(cursor==total,"incomplete output timeline")
    require(all(set(t["deps"])<=set(jobs) for t in jobs.values()),"missing dependency")
    # Bounded acyclic graph; tasks are ordered by presentation, not necessarily execution.
    visiting=set();done=set()
    def visit(name):
        require(name not in visiting,"dependency cycle")
        if name in done:return
        visiting.add(name)
        for dep in jobs[name]["deps"]:visit(dep)
        visiting.remove(name);done.add(name)
    for name in jobs:visit(name)
    active={}; occupied=zero()
    for a in array(plan["active"],"active"):
        fields(a,ACTIVE_FIELDS,"active reservation")
        name=token(a["id"]);sha(a["input_sha256"])
        require(name in jobs and name not in active,"unknown/duplicate active task")
        if a["remaining_seconds"] is not None: seconds(a["remaining_seconds"],"remaining",True)
        res=resources(a["resources"])
        occupied=add(occupied,res)
        active[name]=a
    external={}
    for a in array(plan["external_active"],"external reservations"):
        fields(a,EXTERNAL_FIELDS,"external reservation")
        name=token(a["id"])
        require(name not in jobs and name not in external,"external reservation conflicts with task")
        if a["remaining_seconds"] is not None: seconds(a["remaining_seconds"],"external remaining",True)
        res=resources(a["resources"])
        occupied=add(occupied,res)
        external[name]=a
    # Existing work is never interrupted, even if new limits are below current occupancy.
    # Forecast routes can wait for release; do not launch anything above budget.
    verified=plan["verified_outputs"]
    require(type(verified) is dict and len(verified)<=MAX_TASKS,"verified outputs map")
    for k,v in verified.items():
        require(token(k) in jobs,"verified unknown task");sha(v)
    receipts={}
    for r in array(plan["cache_receipts"],"cache receipts"):
        fields(r,CACHE_FIELDS,"cache receipt")
        k=token(r["id"]);sha(r["input_sha256"]);sha(r["output_sha256"])
        require(k in jobs and k not in receipts,"unknown/duplicate cache receipt")
        receipts[k]=r
    return jobs,budget,active,external,receipts,verified


def optimize(plan):
    jobs,budget,active,external,receipts,verified=validate(plan)
    reuse={}
    cache_rejected=[]
    for name,r in receipts.items():
        t=jobs[name]
        if (r["input_sha256"]==t["input_sha256"] and r["output_sha256"]==verified.get(name)
                and t["renderer"]=="primary" and name not in active):
            reuse[name]=r["output_sha256"]
        else:
            cache_rejected.append(name)
    held={}
    for name,t in jobs.items():
        if t["renderer"]!="primary":held[name]="HOLD_ROUTE_UNQUALIFIED"
        elif name in active:
            if active[name]["input_sha256"]!=t["input_sha256"]:
                held[name]="HOLD_ACTIVE_INPUT_CHANGED_WAIT_EXISTING"
            elif active[name]["resources"]!=t["resources"]:
                held[name]="HOLD_ACTIVE_RESOURCE_CHANGED_WAIT_EXISTING"
            elif not all(d in reuse for d in t["deps"]):
                held[name]="HOLD_ACTIVE_DEPENDENCY_UNVERIFIED"
            elif active[name]["remaining_seconds"] is None:
                held[name]="HOLD_ACTIVE_RELEASE_UNKNOWN"
        elif name not in reuse:
            if t["cost"] is None:held[name]="HOLD_COST_UNKNOWN"
            elif not fits(zero(),t["resources"],budget):held[name]="HOLD_RESOURCE_REQUIREMENT_EXCEEDS_BUDGET"

    # Propagate dependencies on held tasks without stopping independent work.
    changed=True
    while changed:
        changed=False
        for name,t in jobs.items():
            if name not in held and any(d in held for d in t["deps"]):
                held[name]="HOLD_DEPENDENCY"
                changed=True

    children={k:[] for k in jobs}
    for name,t in jobs.items():
        for dep in t["deps"]:children[dep].append(name)
    rank={}
    def critical(name):
        if name not in rank:
            t=jobs[name]
            if name in reuse: own=0
            elif name in active: own=active[name]["remaining_seconds"] or 0
            elif name in held: own=0
            else: own=t["cost"]["seconds"]
            rank[name]=own+max((critical(k) for k in children[name] if k not in held),default=0)
        return rank[name]
    for name in jobs:critical(name)
    completed=set()
    pending=set(jobs)-set(active)-set(held)
    running={}
    timeline=[]
    tnow=0.0
    for name,a in active.items():
        duration=a["remaining_seconds"]
        running[name]={"end":None if duration is None else float(duration),
                       "resources":a["resources"],"complete":name not in held}
        timeline.append({"id":name,"state":"CONTINUE_EXISTING","launch":False,
                         "start":0.0,"end":duration,"resources":a["resources"],
                         "usable_forecast_output":name not in held})
    for name,a in external.items():
        duration=a["remaining_seconds"]
        running[name]={"end":None if duration is None else float(duration),
                       "resources":a["resources"],"complete":False}
        timeline.append({"id":name,"state":"PRESERVE_EXTERNAL","launch":False,
                         "start":0.0,"end":duration,"resources":a["resources"]})
    while pending or any(v["end"] is not None for v in running.values()):
        for name,v in list(running.items()):
            if v["end"] is not None and v["end"]<=tnow:
                if v["complete"]:completed.add(name)
                del running[name]
        # Cache hits can unlock descendants instantly, but never precede dependencies.
        fired=True
        while fired:
            fired=False
            for name in sorted(pending & set(reuse)):
                if set(jobs[name]["deps"])<=completed:
                    pending.remove(name); completed.add(name);fired=True
                    timeline.append({"id":name,"state":"REUSE_VERIFIED","launch":False,
                                     "start":tnow,"end":tnow,"resources":zero(),
                                     "output_sha256":reuse[name]})
        used=zero()
        for v in running.values():used=add(used,v["resources"])
        ready=sorted((name for name in pending if name not in reuse and set(jobs[name]["deps"])<=completed),
                     key=lambda k:(-rank[k],-jobs[k]["cost"]["seconds"],jobs[k]["start_frame"],k))
        for name in ready:
            req=jobs[name]["resources"]
            if not fits(used,req,budget):continue
            end=tnow+jobs[name]["cost"]["seconds"]
            running[name]={"end":end,"resources":req,"complete":True}
            pending.remove(name);used=add(used,req)
            timeline.append({"id":name,"state":"PROJECTED_RENDER","launch":False,
                             "start":tnow,"end":end,"resources":req,
                             "cost_evidence_sha256":jobs[name]["cost"]["evidence_sha256"],
                             "cost_scope":jobs[name]["cost"]["scope"]})
        events=[v["end"] for v in running.values() if v["end"] is not None and v["end"]>tnow]
        if events:tnow=min(events)
        elif pending:
            for name in pending:held[name]="HOLD_WAIT_RESOURCE_OR_UNKNOWN_ACTIVE"
            break
        elif not running or all(v["end"] is None for v in running.values()):break
    ready_now=[x["id"] for x in timeline if x["state"]=="PROJECTED_RENDER" and x["start"]==0.0]
    own_ends=[x["end"] for x in timeline if x["state"]!="PRESERVE_EXTERNAL" and x["end"] is not None]
    predicted=max(own_ends,default=0.0)
    return {"state":"HOLD_PARTIAL" if held else "PROJECTED_COMPLETE","scope":"LAB_COST_FORECAST_ONLY",
            "plan_sha256":hashlib.sha256(json.dumps(plan,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest(),
            "assembly_order":[{"id":k,"start_frame":v["start_frame"],"end_frame":v["end_frame"]} for k,v in jobs.items()],
            "timeline":timeline,"hold":[{"id":k,"reason":held[k]} for k in jobs if k in held],
            "cache_rejected":sorted(cache_rejected),"unknown_measurements":[k for k,t in jobs.items() if t["cost"] is None],
            "ready_now_candidates":ready_now,"projected_makespan_seconds":None if held else predicted,
            "actual_runtime_seconds":None,"launch_authorized":False,"production_ready":False}

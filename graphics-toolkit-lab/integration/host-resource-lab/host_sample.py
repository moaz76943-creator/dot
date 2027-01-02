"""Read-only bounded Linux resource observation for local admission (MIT)."""
from __future__ import annotations

import os
import re
import time
from pathlib import Path, PurePosixPath

MIB=1<<20
CAP={"workers":64,"cpu":512,"ram_mib":2**24,"disk_mib":2**26}
# Explicit conservative fixture policy, not a production reservation.
LIMIT={"workers":2,"cpu":2,"ram_mib":1024,"disk_mib":512}
RESERVE={"workers":0,"cpu":1,"ram_mib":256,"disk_mib":512}
MAX_TEXT=1<<20


def need(ok,reason):
    if not ok:raise ValueError(reason)


def number(text,upper=2**63-1):
    need(type(text) is str and re.fullmatch(r"[0-9]{1,19}",text) is not None,"invalid integer")
    v=int(text);need(v<=upper,"integer bound");return v


def read_small(path):
    # Fixed Linux proc/cgroup observations only; never arbitrary requests.
    with path.open("rb") as f:raw=f.read(MAX_TEXT+1)
    need(len(raw)<=MAX_TEXT,"kernel observation byte bound")
    return raw.decode("ascii").strip()


def parse_cpu_max(text):
    fields=text.split();need(len(fields)==2,"invalid cpu.max")
    period=number(fields[1],10**9);need(period>0,"zero period")
    if fields[0]=="max":return None
    return number(fields[0])//period


def parse_cpuset(text):
    need(type(text) is str and len(text)<=16384,"cpuset text bound")
    if not text:return []
    parts=text.split(",");need(len(parts)<=1024,"cpuset intervals bound")
    spans=[]
    for part in parts:
        v=part.split("-");need(len(v) in (1,2),"bad cpuset interval")
        a=number(v[0],2**20);b=number(v[-1],2**20)
        need(a<=b,"inverted cpuset");spans.append((a,b))
    spans.sort()
    need(all(spans[i][1]<spans[i+1][0] for i in range(len(spans)-1)),"overlap in cpuset")
    return spans


def mem_limit(text):
    return None if text=="max" else number(text)


def unescape_mount(s):
    escapes={"040":" ","011":"\t","012":"\n","134":"\\"}
    def f(m):
        need(m.group(1) in escapes,"unknown mount escape");return escapes[m.group(1)]
    return re.sub(r"\\([0-7]{3})",f,s)


def abs_path(s):
    p=PurePosixPath(s)
    need(p.is_absolute() and ".." not in p.parts and str(p)==s,"unsafe/malformed kernel path")
    return p


def cgroup_chain(cgroup,mountinfo):
    rows=[l[3:] for l in cgroup.splitlines() if l.startswith("0::")]
    need(len(rows)==1,"unified cgroup missing/ambiguous")
    proc=abs_path(rows[0]); candidates=[]
    for line in mountinfo.splitlines():
        left,sep,right=line.partition(" - ")
        if not sep or not right.startswith("cgroup2 "):continue
        parts=left.split();need(len(parts)>=6,"bad mountinfo")
        root=abs_path(unescape_mount(parts[3]));mount=abs_path(unescape_mount(parts[4]))
        # Only standard kernel filesystem view, never a data-selected mount.
        if mount!=PurePosixPath("/sys/fs/cgroup"):continue
        need(proc.is_relative_to(root),"cgroup mount/process mismatch")
        # A non-root visible mount cannot prove all ancestor caps.
        need(root==PurePosixPath("/"),"ancestor quota visibility incomplete")
        candidates.append(mount/proc.relative_to(root))
    need(len(candidates)==1,"cgroup v2 mount missing/ambiguous")
    p=Path(candidates[0]);chain=[]
    while True:
        need(p.is_relative_to(Path("/sys/fs/cgroup")),"cgroup path escape")
        chain.append(p)
        if p==Path("/sys/fs/cgroup"):return chain
        need(len(chain)<64,"cgroup ancestry bound");p=p.parent


def cap_cpu(samples,affinity):
    # Every ancestor must be observed; affinity IDs remain local.
    need(type(affinity) is set and len(affinity)<=4096 and all(type(x) is int and 0<=x<=2**20 for x in affinity),"invalid affinity")
    remaining=set(affinity);quotas=[]
    need(1<=len(samples)<=64,"missing ancestor observations")
    for row in samples:
        need(set(row)=={"quota","cpuset"},"missing CPU observation")
        q=parse_cpu_max(row["quota"]);spans=parse_cpuset(row["cpuset"])
        if q is not None:quotas.append(q)
        remaining={x for x in remaining if any(a<=x<=b for a,b in spans)}
    cpu=min([len(remaining),CAP["cpu"],*quotas])
    return {"slots":cpu,"affinity_count":len(affinity),"effective_intersection":len(remaining),
            "finite_quota_floor_min":min(quotas) if quotas else None,"ancestors_observed":len(samples)}


def cap_memory(samples,host_available):
    available=number(host_available)
    caps=[];need(1<=len(samples)<=64,"missing memory ancestors")
    for row in samples:
        need(set(row)=={"max","high","current"},"missing memory observation")
        current=number(row["current"])
        for key in ("max","high"):
            lim=mem_limit(row[key])
            if lim is not None:caps.append(max(0,lim-current))
    return {"available_mib":min([available,*caps])//MIB,
            "host_available_mib":available//MIB,
            "finite_ancestor_headroom_mib":min(caps)//MIB if caps else None,
            "ancestors_observed":len(samples)}


def host_mem():
    rows=[l.split() for l in read_small(Path("/proc/meminfo")).splitlines() if l.startswith("MemAvailable:")]
    need(len(rows)==1 and len(rows[0])==3 and rows[0][2]=="kB","missing host available memory")
    return str(number(rows[0][1],(2**63-1)//1024)*1024)


def actual_sample():
    observed=time.monotonic_ns()//1_000_000
    reasons=[];cpu_detail={"slots":0};mem_detail={"available_mib":0}
    try:affinity=set(os.sched_getaffinity(0));cpu_detail["affinity_count"]=len(affinity)
    except (AttributeError,OSError):affinity=None;reasons.append("AFFINITY_UNKNOWN")
    try:host_available=host_mem();mem_detail["host_available_mib"]=int(host_available)//MIB
    except (OSError,ValueError,UnicodeError):host_available=None;reasons.append("HOST_MEMORY_UNKNOWN")
    try:
        chain=cgroup_chain(read_small(Path("/proc/self/cgroup")),read_small(Path("/proc/self/mountinfo")))
    except (OSError,ValueError,UnicodeError):chain=[];reasons.append("CGROUP_V2_ANCESTORS_UNAVAILABLE")
    if chain and affinity is not None:
        try:cpu_detail=cap_cpu([{"quota":read_small(p/"cpu.max"),"cpuset":read_small(p/"cpuset.cpus.effective")} for p in chain],affinity)
        except (OSError,ValueError,UnicodeError):reasons.append("CPU_CGROUP_OBSERVATION_INVALID")
    if chain and host_available is not None:
        try:mem_detail=cap_memory([{"max":read_small(p/"memory.max"),"high":read_small(p/"memory.high"),"current":read_small(p/"memory.current")} for p in chain],host_available)
        except (OSError,ValueError,UnicodeError):reasons.append("MEMORY_CGROUP_OBSERVATION_INVALID")
    disk=0
    try:
        v=os.statvfs("/tmp");need(v.f_frsize>0 and v.f_bavail>=0,"invalid filesystem observation")
        disk=min(CAP["disk_mib"],v.f_frsize*v.f_bavail//MIB)
    except (OSError,ValueError):reasons.append("TMP_DISK_UNKNOWN")
    cpu=cpu_detail["slots"];ram=min(CAP["ram_mib"],mem_detail["available_mib"])
    available={"workers":min(LIMIT["workers"],cpu) if ram>0 else 0,"cpu":cpu,"ram_mib":ram,"disk_mib":disk}
    sample={"observed_ms":observed,"max_age_ms":5000,"limit":dict(LIMIT),"available":available,"reserve":dict(RESERVE)}
    elapsed=time.monotonic_ns()//1_000_000-observed
    return {"status":"READ_ONLY_HOST_OBSERVATION","sample":sample,"observed_cpu":cpu_detail,
            "observed_memory":mem_detail,"tmp_available_mib":disk,
            "workspace_render_allowed":False,"elapsed_ms":elapsed,"reasons":reasons,
            "performance_prediction":False,"dispatch_authorized":False}

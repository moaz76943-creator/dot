"""Actual read-only sample + pure admission comparison; no ledger or jobs."""
from pathlib import Path
import hashlib
import importlib.util
import json
import os
import time
from host_sample import actual_sample, LIMIT, RESERVE

PIN="b746c90c1bc1cdeea938433923ffbea14adbea84f4d19f939fadb9aeb121cd46"
source=Path(__file__).resolve().parents[1]/"admission-lab/admission.py"
assert source.resolve(strict=True)==source and hashlib.sha256(source.read_bytes()).hexdigest()==PIN
spec=importlib.util.spec_from_file_location("fixed_pure_admission",source)
admission=importlib.util.module_from_spec(spec);spec.loader.exec_module(admission)
assert hashlib.sha256(source.read_bytes()).hexdigest()==PIN

def key(s):return hashlib.sha256(("synthetic:"+s).encode()).hexdigest()
def requests():
    return [
      {"job":"small-fixture","content_key":key("small"),"lease_sha":key("lease-small"),"attempt":1,
       "priority":25,"resources":{"workers":1,"cpu":1,"ram_mib":128,"disk_mib":64}},
      {"job":"large-fixture","content_key":key("large"),"lease_sha":key("lease-large"),"attempt":1,
       "priority":75,"resources":{"workers":1,"cpu":4,"ram_mib":4096,"disk_mib":256}},
    ]
def compare(sample):
    p=admission.propose({"revision":0,"leases":[]},sample,requests(),now_ms=time.monotonic_ns()//1_000_000)
    return {"sample_sha256":p["sample_sha256"],"sample_fresh":p["sample_fresh"],
            "resource_budget":p["resource_budget"],"decisions":p["decisions"],
            "proposed_count":len(p["proposed_leases"]),"dispatch_authorized":False,
            "persisted":False,"scope":"SYNTHETIC_REQUESTS_ONLY"}
if __name__=="__main__":
    actual=actual_sample()
    # Optional diagnostic: actual caller working volume. No private path recorded.
    v=os.statvfs(".")
    actual["caller_volume_available_kib_diagnostic"]=v.f_frsize*v.f_bavail//1024
    actual["caller_volume_not_used_for_render_capacity"]=True
    actual_cmp=compare(actual["sample"])
    known={"observed_ms":time.monotonic_ns()//1_000_000,"max_age_ms":5000,"limit":dict(LIMIT),
           "available":{"workers":4,"cpu":8,"ram_mib":4096,"disk_mib":4096},"reserve":dict(RESERVE)}
    print(json.dumps({"scope":"READ_ONLY_ACTUAL_RESOURCE_SAMPLE_AND_SYNTHETIC_COMPARISON",
                      "admission_sha256":PIN,"actual":actual,"actual_comparison":actual_cmp,
                      "synthetic_known_sample":known,"known_comparison":compare(known),
                      "real_job_dispatched":False,"performance_prediction":False,
                      "production_ready":False},indent=2))

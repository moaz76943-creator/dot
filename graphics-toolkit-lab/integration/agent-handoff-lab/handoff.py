"""Pure handoff validator for a trusted manager; no dispatch or publishing (MIT)."""
from __future__ import annotations

import hashlib
import json
import re

MAX_BYTES = 1 << 20
MAX_ROWS = 80
TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}\Z")
SHA = re.compile(r"[0-9a-f]{64}\Z")
CHECKS = {
    "synthetic": ("identity", "fixture", "contract"),
    "reference": ("identity", "mechanical", "policy", "contract"),
    "candidate-review": ("identity", "mechanical", "visual", "audio", "policy"),
}


class Held(ValueError):
    pass


def need(ok, reason):
    if not ok:
        raise Held(reason)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                  ensure_ascii=True, allow_nan=False).encode()).hexdigest()


def fields(value, keys, label):
    need(type(value) is dict and set(value)==set(keys.split()), f"invalid {label} fields")


def token(value):
    need(type(value) is str and TOKEN.fullmatch(value) is not None, "invalid identifier")
    return value


def sha(value):
    need(type(value) is str and SHA.fullmatch(value) is not None, "invalid SHA-256")
    return value


def rows(value, limit=MAX_ROWS):
    need(type(value) is list and len(value)<=limit, "array limit")
    return value


def unique_pairs(pairs):
    result={}
    for k,v in pairs:
        need(k not in result,"duplicate JSON key")
        result[k]=v
    return result


def loads(payload):
    need(type(payload) in (bytes,str) and len(payload)<=MAX_BYTES,"JSON byte limit")
    if type(payload) is str:
        need(len(payload.encode("utf-8"))<=MAX_BYTES,"JSON byte limit")
    try:
        return json.loads(payload,object_pairs_hook=unique_pairs,
                          parse_constant=lambda _: (_ for _ in ()).throw(Held("nonfinite JSON")))
    except (ValueError,UnicodeError,RecursionError) as exc:
        raise Held("invalid JSON") from exc


def plan_identity(plan):
    fields(plan,"job topic fixture lane scope manager worker verifier input_sha attempt lease_sha","plan")
    for k in ("job","topic","fixture","lane","manager","worker","verifier"):
        token(plan[k])
    need(len({plan[k] for k in ("manager","worker","verifier")})==3,"roles must be distinct")
    need(type(plan["scope"]) is str and plan["scope"] in CHECKS,"unknown evidence scope")
    need(type(plan["attempt"]) is int and 1<=plan["attempt"]<=1000,"invalid attempt")
    sha(plan["input_sha"]);sha(plan["lease_sha"])
    return digest(plan)


def artifact_manifest(values):
    result={}
    for row in rows(values):
        fields(row,"id bytes sha256","artifact")
        key=token(row["id"])
        need(key not in result,"duplicate artifact")
        need(type(row["bytes"]) is int and 0<row["bytes"]<=1<<32,"invalid artifact size")
        sha(row["sha256"])
        result[key]=row
    need(result,"empty output manifest")
    # Canonical ordering avoids equivalent manifests creating different digests.
    return [result[k] for k in sorted(result)]


def binding(plan, plan_sha):
    return {k:plan[k] for k in ("job","attempt","input_sha","lease_sha","scope")} | {"plan_sha":plan_sha}


def same_binding(value, expected):
    need(all(value[k]==v and type(value[k]) is type(v) for k,v in expected.items()),
         "stale or mismatched stage identity")


def reservation_check(plan, identity, reservations):
    prior=None; seen=set()
    for r in rows(reservations,256):
        fields(r,"job topic fixture lane plan_sha input_sha lease_sha attempt state","reservation")
        for k in ("job","topic","fixture","lane"):token(r[k])
        for k in ("plan_sha","input_sha","lease_sha"):sha(r[k])
        need(type(r["attempt"]) is int and 1<=r["attempt"]<=1000,"invalid reservation attempt")
        need(r["state"] in ("reserved","working","completed","held"),"invalid reservation state")
        need(r["job"] not in seen,"ambiguous authoritative reservation")
        seen.add(r["job"])
        if r["job"]==plan["job"]:
            need(all(r[k]==plan[k] for k in ("topic","fixture","lane","input_sha","lease_sha","attempt"))
                 and r["plan_sha"]==identity,"stale or changed existing job")
            prior=r
        elif r["topic"]==plan["topic"] or r["fixture"]==plan["fixture"]:
            raise Held("duplicate topic or fixture: consult authoritative ledger")
    need(prior is not None,"no authoritative reservation")
    need(prior["state"]!="held","reservation held")
    return prior["state"]


def event_header(event, stage, actor, bind, extra):
    keys=" ".join(bind)+" stage actor "+extra
    fields(event,keys.strip(),stage)
    same_binding(event,bind)
    need(event["stage"]==stage and event["actor"]==actor,"invalid role or stage")


def verify_observations(plan, bind, manifest, event, observations):
    fields(observations,"observer artifacts checks","trusted observations")
    need(observations["observer"]==plan["verifier"],"observation authority mismatch")
    mh=digest(manifest)
    need(event["manifest_sha"]==mh,"verification manifest mismatch")
    need(artifact_manifest(observations["artifacts"])==manifest,"actual output digest/size mismatch")
    required=set(CHECKS[plan["scope"]]); got={}
    for record in rows(observations["checks"],12):
        fields(record," ".join(bind)+" verifier manifest_sha check result measured measurement_sha","measured check")
        same_binding(record,bind)
        need(record["verifier"]==plan["verifier"] and record["manifest_sha"]==mh,
             "stale or wrong verification authority")
        check=token(record["check"])
        need(check in required and check not in got,"unknown or duplicate measured check")
        need(record["measured"] is True and record["result"] in ("PASS","FAIL","HOLD"),
             "unmeasured or invalid check")
        sha(record["measurement_sha"])
        got[check]=digest(record)
        need(record["result"]=="PASS","independent measured QA not PASS")
    need(set(got)==required,"missing independent measured QA")
    receipt_ids=event["receipts"]
    for item in rows(receipt_ids,12):sha(item)
    need(len(set(receipt_ids))==len(receipt_ids) and set(receipt_ids)==set(got.values()),
         "missing, fabricated or stale receipt digest")


def evaluate(plan, events, reservations, trusted_observations=None):
    """Trusted ledger/observation adapter supplies external facts. Never executes or reserves."""
    try:
        identity=plan_identity(plan); bind=binding(plan,identity)
        state=reservation_check(plan,identity,reservations)
        events=rows(events,3)
        result={"plan_sha":identity,"scope":plan["scope"],"publish":False,
                "release_approved":False,"launch_authorized":False,"job":plan["job"]}
        if not events:
            need(state=="reserved","in-flight/completed job requires original event journal")
            return result|{"status":"PLAN_READY","next":"manager routes worker under ledger lock"}
        event_header(events[0],"implement",plan["worker"],bind,"result artifacts")
        need(events[0]["result"]=="IMPLEMENTED","implementation not complete")
        manifest=artifact_manifest(events[0]["artifacts"]);result["manifest_sha"]=digest(manifest)
        if len(events)==1:
            need(state!="completed","completed reservation missing independent journal")
            return result|{"status":"IMPLEMENTED","next":"independent verifier; never relaunch worker"}
        event_header(events[1],"verify",plan["verifier"],bind,"manifest_sha receipts")
        verify_observations(plan,bind,manifest,events[1],trusted_observations)
        if len(events)==2:
            need(state!="completed","completed reservation missing manager decision")
            return result|{"status":"VERIFIED_REVIEW_ONLY","next":"manager decision; never relaunch"}
        event_header(events[2],"decide",plan["manager"],bind,"manifest_sha decision")
        need(events[2]["manifest_sha"]==digest(manifest),"manager decision refers to wrong output")
        need(events[2]["decision"]=="REVIEW_ACCEPTED","manager holds")
        return result|{"status":"REVIEW_ACCEPTED","next":"record result under external ledger lock; no publishing"}
    except (Held,KeyError,TypeError,ValueError,AttributeError,RecursionError) as exc:
        return {"status":"HOLD","reason":str(exc)[:180],"publish":False,
                "release_approved":False,"launch_authorized":False}

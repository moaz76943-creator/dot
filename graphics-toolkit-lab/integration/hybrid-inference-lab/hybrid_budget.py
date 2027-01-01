"""Dry-run-only hybrid inference contract; no provider SDK, keys, dispatch, or spend."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import re

ID = re.compile(r"[A-Za-z][A-Za-z0-9_.-]{0,63}\Z")
SHA = re.compile(r"[0-9a-f]{64}\Z")
MAX_JSON = 1 << 20
LAB_CAP_CENTS = 500
MAX_RETRIES = 2
BATCH = {"version","batch_id","fps","currency","cap_cents","max_retries_per_clip",
         "auto_refill","approval_receipt_id","requests"}
REQUEST = {"scene_id","start_frame","end_frame","scene_input_sha256","model_id","mode",
           "width","height","seed","prompt_id","prompt_sha256","assets","retry_limit"}
MODEL = {"id","provider_id","revision_sha256","capability_evidence_sha256","rights_evidence_sha256",
         "commercial_allowed","seed_supported","seed_min","seed_max","price_quote_sha256","price_verified",
         "quote_issued_utc","quote_expires_utc","all_charges_included","capabilities"}
CAPABILITY = {"mode","width","height","duration_frames","source_image_count","pricing"}
PRICE = {"basis","rate_microusd","setup_fee_microusd","minimum_usage_microusd",
         "gpu_count","billing_quantum_ms","setup_ms","optimistic_runtime_ms","worst_runtime_ms"}
ASSET = {"id","sha256","kind","source_evidence_sha256","verified","commercial_allowed"}
APPROVAL = {"id","intent_sha256","currency","max_cents","owner_approved",
            "signature_verified","approval_evidence_sha256","issued_utc","expires_utc"}


class ContractError(ValueError):
    pass


def require(ok, reason):
    if not ok:
        raise ContractError(reason)


def fields(obj, expected, label):
    require(type(obj) is dict and set(obj)==expected,f"{label}: missing or unexpected fields")


def items(obj,lo,hi,label):
    require(type(obj) is list and lo<=len(obj)<=hi,f"{label}: list size out of bounds")
    return obj


def integer(v,lo,hi,label):
    require(type(v) is int and lo<=v<=hi,f"{label}: integer out of bounds")
    return v


def token(v,label):
    require(type(v) is str and ID.fullmatch(v) is not None,f"{label}: invalid opaque ID")
    return v


def digest(v,label):
    require(type(v) is str and SHA.fullmatch(v) is not None,f"{label}: missing/invalid SHA256")
    return v


def choice(v,allowed,label):
    require(type(v) is str and v in allowed,f"{label}: unknown value")
    return v


def utc(value,label):
    require(type(value) is str and re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ",value) is not None,
            f"{label}: canonical UTC timestamp required")
    try:
        return dt.datetime.fromisoformat(value[:-1]+"+00:00")
    except ValueError as exc:
        raise ContractError(f"{label}: invalid time") from exc


def _pairs(seq):
    out={}
    for k,v in seq:
        require(k not in out,"duplicate JSON key")
        out[k]=v
    return out


def _constant(_):
    raise ContractError("nonfinite JSON")


def parse_payload(raw):
    require(type(raw) in (str,bytes) and len(raw)<=MAX_JSON,"bounded JSON data required")
    try:
        if type(raw) is str:raw=raw.encode("utf-8")
        require(len(raw)<=MAX_JSON,"JSON byte limit")
        return json.loads(raw,object_pairs_hook=_pairs,parse_constant=_constant)
    except (ValueError,UnicodeError,RecursionError) as exc:raise ContractError("invalid JSON") from exc


def sha_json(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()


def dimensions(obj):
    w=integer(obj["width"],64,4096,"width");h=integer(obj["height"],64,4096,"height")
    require(w%2==0 and h%2==0,"even dimensions required")
    return w,h


def cap_key(obj,frames,image_count):
    mode=choice(obj["mode"],{"text_video","image_video"},"mode")
    integer(image_count,0,8,"source image count")
    require((mode=="text_video" and image_count==0) or (mode=="image_video" and image_count>=1),
            "mode/source image count mismatch")
    return (mode,*dimensions(obj),frames,image_count)


def price_check(price):
    fields(price,PRICE,"price")
    basis=choice(price["basis"],{"gpu_hour","output_second","clip"},"price basis")
    integer(price["rate_microusd"],1,1_000_000_000,"known positive rate")
    integer(price["setup_fee_microusd"],0,1_000_000_000,"setup fee")
    integer(price["minimum_usage_microusd"],0,1_000_000_000,"minimum charge")
    if basis=="gpu_hour":
        integer(price["gpu_count"],1,32,"GPU count")
        integer(price["billing_quantum_ms"],1,3_600_000,"billing quantum")
        integer(price["setup_ms"],0,3_600_000,"GPU setup time")
        optimistic=integer(price["optimistic_runtime_ms"],1,3_600_000,"optimistic runtime")
        integer(price["worst_runtime_ms"],optimistic,3_600_000,"worst runtime")
    else:
        require(type(price["gpu_count"]) is int and price["gpu_count"]==0
                and type(price["setup_ms"]) is int and price["setup_ms"]==0
                and price["optimistic_runtime_ms"] is None and price["worst_runtime_ms"] is None,
                "non-GPU billing must have known setup fee and no invented runtime")
        if basis=="clip":
            require(type(price["billing_quantum_ms"]) is int and price["billing_quantum_ms"]==0,
                    "clip billing quantum must be zero")
        else:integer(price["billing_quantum_ms"],1,60_000,"output billing quantum")


def model_index(models,now):
    result={}
    for m in items(models,1,32,"trusted models"):
        fields(m,MODEL,"model registry entry")
        key=token(m["id"],"model ID")
        require(key not in result,"duplicate model registry ID")
        token(m["provider_id"],"provider ID")
        for k in ("revision_sha256","capability_evidence_sha256","rights_evidence_sha256","price_quote_sha256"):
            digest(m[k],k)
        require(m["commercial_allowed"] is True and m["seed_supported"] is True,
                "model rights or explicit seed capability unverified")
        seed_min=integer(m["seed_min"],0,2**32-1,"model seed minimum")
        integer(m["seed_max"],seed_min,2**32-1,"model seed maximum")
        require(m["price_verified"] is True and m["all_charges_included"] is True,
                "price or complete charge coverage unknown")
        issued=utc(m["quote_issued_utc"],"quote issued");expires=utc(m["quote_expires_utc"],"quote expiry")
        require(issued<=now<expires,"price quote absent, future or stale")
        capabilities={}
        for c in items(m["capabilities"],1,64,"capabilities"):
            fields(c,CAPABILITY,"capability")
            frame_count=integer(c["duration_frames"],1,1800,"capability duration")
            k=cap_key(c,frame_count,c["source_image_count"])
            require(k not in capabilities,"duplicate exact capability")
            price_check(c["pricing"])
            capabilities[k]=c
        result[key]=(m,capabilities)
    return result


def asset_index(assets):
    result={}
    for a in items(assets,1,256,"trusted assets"):
        fields(a,ASSET,"asset registry entry")
        key=token(a["id"],"asset ID")
        require(key not in result,"duplicate asset registry ID")
        digest(a["sha256"],"asset bytes");digest(a["source_evidence_sha256"],"asset provenance")
        choice(a["kind"],{"prompt","image"},"asset kind")
        require(a["verified"] is True and a["commercial_allowed"] is True,"asset provenance or rights unverified")
        result[key]=a
    return result


def ceil_div(n,d):return (n+d-1)//d


def attempt(price,frames,worst):
    rate=price["rate_microusd"];basis=price["basis"];q=price["billing_quantum_ms"]
    if basis=="gpu_hour":
        runtime=price["worst_runtime_ms" if worst else "optimistic_runtime_ms"]
        billed_ms=ceil_div(price["setup_ms"]+runtime,q)*q
        usage=ceil_div(rate*price["gpu_count"]*billed_ms,3_600_000)
    elif basis=="output_second":
        billed_ms=ceil_div(frames*1000,30*q)*q
        usage=ceil_div(rate*billed_ms,1000)
    else:
        billed_ms=None;usage=rate
    micro=max(usage,price["minimum_usage_microusd"])+price["setup_fee_microusd"]
    # Conservative per-attempt cents; assumes all failed attempts incur full modeled charge.
    return {"usage_microusd":usage,"total_microusd":micro,
            "charged_ceiling_cents":ceil_div(micro,10_000),"billed_ms":billed_ms}


def approval_status(ref,receipts,intent,cap,now):
    by={}
    for r in items(receipts,0,32,"trusted approval registry"):
        fields(r,APPROVAL,"approval receipt")
        key=token(r["id"],"approval ID")
        require(key not in by,"duplicate approval ID")
        digest(r["intent_sha256"],"approval intent");digest(r["approval_evidence_sha256"],"approval evidence")
        require(r["currency"]=="USD","approval currency")
        integer(r["max_cents"],1,LAB_CAP_CENTS,"approved max")
        issued=utc(r["issued_utc"],"approval issued");expires=utc(r["expires_utc"],"approval expiry")
        require(issued<expires,"invalid approval validity interval")
        by[key]=(r,issued,expires)
    if ref is None:return "HOLD_NO_EXPLICIT_APPROVAL"
    token(ref,"approval reference")
    if ref not in by:return "HOLD_APPROVAL_NOT_VERIFIED"
    r,issued,expires=by[ref]
    if (r["intent_sha256"]!=intent or r["max_cents"]<cap or r["owner_approved"] is not True
            or r["signature_verified"] is not True or not issued<=now<expires):
        return "HOLD_APPROVAL_SCOPE_SIGNATURE_OR_TIME_MISMATCH"
    return "APPROVAL_REFERENCE_MATCHED_DRY_RUN_ONLY"


def plan_batch(batch,*,trusted_models,trusted_assets,trusted_approval_receipts,as_of_utc):
    """Only calculate; caller-owned registries must come from independent verification."""
    fields(batch,BATCH,"batch")
    require(batch["version"]=="0.1" and type(batch["fps"]) is int and batch["fps"]==30
            and batch["currency"]=="USD","contract/fps/currency mismatch")
    token(batch["batch_id"],"batch ID")
    cap=integer(batch["cap_cents"],1,LAB_CAP_CENTS,"dry-run cap")
    retry_max=integer(batch["max_retries_per_clip"],0,MAX_RETRIES,"batch retry ceiling")
    require(batch["auto_refill"] is False,"automatic refill forbidden")
    now=utc(as_of_utc,"trusted check time")
    models=model_index(trusted_models,now);assets=asset_index(trusted_assets)
    seen_ids=set();seen_content=set();used_assets=set();used_models=set();rows=[]
    previous_end=0
    for r in items(batch["requests"],1,30,"requests"):
        fields(r,REQUEST,"request")
        scene=token(r["scene_id"],"scene ID")
        require(scene not in seen_ids,"duplicate scene ID");seen_ids.add(scene)
        start=integer(r["start_frame"],0,1799,"start frame")
        end=integer(r["end_frame"],start+1,1800,"end frame")
        require(start>=previous_end,"overlapping or out-of-order scene clock")
        previous_end=end # gaps allowed when non-generated scenes occupy them
        digest(r["scene_input_sha256"],"scene/receipt input digest")
        model_id=token(r["model_id"],"model")
        require(model_id in models,"unknown model")
        record,capabilities=models[model_id];used_models.add(model_id)
        asset_rows=items(r["assets"],0,8,"source assets")
        key=cap_key(r,end-start,len(asset_rows))
        require(key in capabilities,"unverified duration/resolution/mode")
        price=capabilities[key]["pricing"]
        integer(r["seed"],record["seed_min"],record["seed_max"],"explicit model-supported seed")
        retries=integer(r["retry_limit"],0,retry_max,"request retries")
        prompt_id=token(r["prompt_id"],"prompt ID")
        digest(r["prompt_sha256"],"prompt hash")
        require(prompt_id in assets and assets[prompt_id]["kind"]=="prompt"
                and assets[prompt_id]["sha256"]==r["prompt_sha256"],"prompt provenance mismatch")
        used_assets.add(prompt_id)
        refs=set();ordered_hashes=[]
        for a in asset_rows:
            fields(a,{"id","sha256"},"source asset")
            ident=token(a["id"],"source asset ID");digest(a["sha256"],"source asset bytes")
            require(ident not in refs and ident in assets and assets[ident]["kind"]=="image"
                    and assets[ident]["sha256"]==a["sha256"],"duplicate/unverified source image")
            refs.add(ident);ordered_hashes.append(a["sha256"]);used_assets.add(ident)
        require((r["mode"]=="text_video" and not refs) or (r["mode"]=="image_video" and refs),
                "image-to-video requires verified source image; text-only forbids images")
        content=sha_json({"model_id":model_id,"provider_id":models[model_id][0]["provider_id"],
                          "model_revision":models[model_id][0]["revision_sha256"],
                          "capability_evidence":models[model_id][0]["capability_evidence_sha256"],
                          "scene_input":r["scene_input_sha256"],
                          "prompt":r["prompt_sha256"],"source_images":ordered_hashes,
                          "mode":r["mode"],"duration":end-start,"resolution":[r["width"],r["height"]],"seed":r["seed"]})
        require(content not in seen_content,"duplicate inferred clip request; reuse verified output instead")
        seen_content.add(content)
        low=attempt(price,end-start,False);high=attempt(price,end-start,True)
        rows.append({"scene_id":scene,"content_sha256":content,"start_frame":start,"end_frame":end,
                     "provider_id":models[model_id][0]["provider_id"],"price_quote_sha256":models[model_id][0]["price_quote_sha256"],
                     "optimistic_attempt":low,"worst_attempt":high,"worst_attempt_count":retries+1,
                     "optimistic_cents":low["charged_ceiling_cents"],
                     "worst_cents":high["charged_ceiling_cents"]*(retries+1)})
    intent=sha_json({"batch":{k:v for k,v in batch.items() if k!="approval_receipt_id"},
                     "model_records":[models[k][0] for k in sorted(used_models)],
                     "asset_records":[assets[k] for k in sorted(used_assets)]})
    approval=approval_status(batch["approval_receipt_id"],trusted_approval_receipts,intent,cap,now)
    optimistic=sum(r["optimistic_cents"] for r in rows)
    worst=sum(r["worst_cents"] for r in rows)
    within=worst<=cap
    state=("HOLD_WORST_CASE_CAP_EXCEEDED" if not within else approval)
    return {"state":state,"scope":"HYPOTHETICAL_LOCAL_DRY_RUN_ONLY","batch_intent_sha256":intent,
            "currency":"USD","cap_cents":cap,"optimistic_cents":optimistic,"worst_cents":worst,
            "remaining_cents_under_cap":cap-worst,"within_cap":within,"approval_status":approval,
            "requests":rows,"actual_spend_cents":0,"dispatch_authorized":False,
            "provider_api_calls":0,"gpu_execution":False,"auto_refill":False}

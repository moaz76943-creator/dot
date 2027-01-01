"""Original offline storyboard metadata gate; not a semantic or visual reviewer."""
from __future__ import annotations
import hashlib
import json
import math
import re
import sys

ID = re.compile(r"[A-Za-z][A-Za-z0-9_.-]{0,63}\Z")
CAMERAS = {"locked", "dolly", "orbit", "pan", "macro_push", "tracked"}
ROLES = {"hook", "problem", "action", "result", "context", "transition", "cta"}
SCALES = {"wide", "medium", "close", "macro", "ui_detail"}
DETAILS = {"close", "macro", "ui_detail"}
ESTABLISH = {"wide", "medium"}
BEAT_FIELDS = {"shot_id", "roles", "scale", "thread", "input_token", "action_token",
               "result_token", "hook_frame", "cta_overlay"}
CTA_FIELDS = {"active_earliest_frame", "active_latest_frame", "require_persistent_overlay"}
MAX_BYTES = 1 << 20
MAX_RAW_LABEL_CHARS = 180
MAX_RAW_LABEL_BYTES = 512
MAX_JSON_STRING_CHARS = 4096
MAX_JSON_NODES = 100_000
MAX_JSON_DEPTH = 32
MAX_JSON_CONTAINER = 256
SCENE_REQUIRED = {"contract_version", "fps", "total_frames", "shots"}
SCENE_OPTIONAL = {"output", "dependencies", "runtime_ids"}
SHOT_REQUIRED = {"id", "start_frame", "end_frame", "asset_ids", "camera_track", "visual_action", "visible_result"}
SHOT_OPTIONAL = {"profile", "purpose", "renderer"}
SHA = re.compile(r"[0-9a-f]{64}\Z")

class StoryboardError(ValueError):
    pass

def expect(condition, message):
    if not condition:
        raise StoryboardError(message)

def token(value, label):
    expect(type(value) is str and ID.fullmatch(value) is not None, f"{label}: invalid token")
    return value

def integer(value, lo, hi, label):
    expect(type(value) is int and lo <= value <= hi, f"{label}: invalid integer frame")
    return value

def fields(value, allowed, label):
    expect(type(value) is dict and set(value) == allowed, f"{label}: missing/unexpected fields")

def bounded_list(value, lo, hi, label):
    expect(type(value) is list and lo <= len(value) <= hi, f"{label}: invalid list")
    return value

def _unique(pairs):
    out = {}
    for key, value in pairs:
        expect(key not in out, "duplicate JSON key")
        out[key] = value
    return out

def _constant(_):
    raise StoryboardError("nonfinite JSON")

def _bounded_json(value):
    """Bound direct Python objects before normalization or whole-payload serialization.

    Counts canonical UTF-8 JSON size incrementally using only bounded scalar
    encodings; exact builtins only, cycle detection, finite numbers, limits on
    containers, nodes and depth. Shared acyclic nodes are counted each time.
    """
    remaining = MAX_BYTES
    nodes = 0
    active = set()

    def spend(n):
        nonlocal remaining
        remaining -= n
        expect(remaining >= 0, "direct JSON byte limit exceeded")

    def visit(v, depth=0):
        nonlocal nodes
        nodes += 1
        expect(nodes <= MAX_JSON_NODES and depth <= MAX_JSON_DEPTH, "direct JSON node/depth limit exceeded")
        typ = type(v)
        if typ is str:
            # Cheap raw character bound before UTF-8 encoding or string normalization.
            expect(len(v) <= MAX_JSON_STRING_CHARS, "direct JSON raw string limit exceeded")
            expect(len(v) <= remaining, "direct JSON byte limit exceeded")
            try:
                encoded = json.dumps(v, ensure_ascii=False).encode("utf-8")
            except UnicodeError as exc:
                raise StoryboardError("invalid direct JSON Unicode") from exc
            spend(len(encoded))
        elif typ is bool:
            spend(4 if v else 5)
        elif v is None:
            spend(4)
        elif typ is int:
            expect(v.bit_length() <= 64, "direct JSON integer bit limit exceeded")
            spend(len(str(v)))
        elif typ is float:
            expect(math.isfinite(v), "nonfinite direct JSON")
            spend(len(json.dumps(v, allow_nan=False)))
        elif typ in (dict, list):
            expect(len(v) <= MAX_JSON_CONTAINER, "direct JSON container limit exceeded")
            marker=id(v)
            expect(marker not in active, "cyclic direct JSON")
            active.add(marker)
            spend(2+max(0,len(v)-1))
            try:
                if typ is dict:
                    for key,item in v.items():
                        expect(type(key) is str, "direct JSON keys must be strings")
                        visit(key,depth+1)
                        spend(1)
                        visit(item,depth+1)
                else:
                    for item in v:
                        visit(item,depth+1)
            finally:
                active.remove(marker)
        else:
            raise StoryboardError("non-JSON direct value")
    visit(value)

def parse_payload(raw):
    expect(type(raw) in (str, bytes), "JSON payload only")
    expect(len(raw) <= MAX_BYTES, "JSON raw length limit exceeded")
    if type(raw) is str:
        try:
            raw = raw.encode("utf-8")
        except UnicodeError as exc:
            raise StoryboardError("invalid JSON Unicode") from exc
    expect(len(raw) <= MAX_BYTES, "JSON byte limit exceeded")
    try:
        value = json.loads(raw, object_pairs_hook=_unique, parse_constant=_constant)
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise StoryboardError("invalid JSON payload") from exc
    fields(value, {"scene_plan", "storyboard"}, "payload")
    return value

def text_key(value):
    # Exact normalized equality only; never interpret natural-language semantics.
    expect(type(value) is str and 2 <= len(value) <= MAX_RAW_LABEL_CHARS,
           "scene label raw character limit or type")
    try:
        size = len(value.encode("utf-8"))
    except UnicodeError as exc:
        raise StoryboardError("invalid scene label Unicode") from exc
    expect(size <= MAX_RAW_LABEL_BYTES, "scene label raw UTF-8 byte limit")
    expect(2 <= len(value.strip())
           and not any(ord(c) < 32 or c in "<>{}`\\" for c in value)
           and not re.search(r"(https?://|file:|/tmp/|\.\./)",value,re.I),
           "action/result scene label must be bounded plain text")
    return " ".join(value.casefold().split())

def shape(obj, required, optional, label):
    expect(type(obj) is dict and required <= set(obj) <= required | optional,
           f"{label}: missing/unexpected fields")

def _scene_shapes(scene):
    shape(scene, SCENE_REQUIRED, SCENE_OPTIONAL, "scene plan")
    for shot in bounded_list(scene["shots"],3,80,"shots"):
        shape(shot,SHOT_REQUIRED,SHOT_OPTIONAL,"scene shot")
        for key in SHOT_OPTIONAL & set(shot):
            token(shot[key], f"shot {key}")
    if "dependencies" in scene:
        for dep in bounded_list(scene["dependencies"],0,256,"dependencies"):
            fields(dep,{"id","sha256"},"dependency record")
            token(dep["id"],"dependency ID")
            expect(type(dep["sha256"]) is str and SHA.fullmatch(dep["sha256"]) is not None,
                   "dependency hash syntax invalid")
    if "runtime_ids" in scene:
        for item in bounded_list(scene["runtime_ids"],0,256,"runtime IDs"):
            token(item,"runtime ID")
    if "output" in scene:
        fields(scene["output"],{"width","height","codec","pix_fmt","crf"},"output record")
        for key in ("width","height","crf"):
            expect(type(scene["output"][key]) is int,"output numeric field must be integer")
        for key in ("codec","pix_fmt"):
            token(scene["output"][key],"output format")
def preflight(scene_plan, storyboard):
    """Considers a subset of scene-contract 0.1 fields, not its provenance/render gates."""
    _bounded_json({"scene_plan":scene_plan,"storyboard":storyboard})
    _scene_shapes(scene_plan)
    expect(scene_plan["contract_version"] == "0.1", "scene-contract 0.1 required")
    expect(type(scene_plan.get("fps")) is int and scene_plan["fps"] == 30, "30fps scene clock required")
    total = integer(scene_plan.get("total_frames"),1,1800,"total_frames")
    shots = bounded_list(scene_plan.get("shots"),3,80,"shots")
    fields(storyboard,{"version","kind","beats","cta_policy"},"storyboard")
    expect(storyboard["version"] == "0.1", "storyboard 0.1 required")
    kind=storyboard["kind"]
    expect(type(kind) is str and kind in {"cultural","app_ad"}, "unknown story kind")
    annotations = bounded_list(storyboard["beats"],len(shots),len(shots),"beats")
    pairs=[];ids=set();exact_tokens=set();exact_text=set();cursor=0
    for i,(shot,beat) in enumerate(zip(shots,annotations)):
        expect(type(shot) is dict, "invalid scene shot")
        ident=token(shot.get("id"),"scene shot ID")
        expect(ident not in ids, "duplicate scene shot ID")
        ids.add(ident)
        start=integer(shot.get("start_frame"),0,total,"start_frame")
        end=integer(shot.get("end_frame"),1,total,"end_frame")
        expect(start==cursor and start<end,"scene clock gap/overlap/nonpositive shot")
        cursor=end
        camera=shot.get("camera_track")
        expect(type(camera) is str and camera in CAMERAS,"unknown scene camera_track")
        assets=tuple(sorted(token(x,"asset ID") for x in bounded_list(shot.get("asset_ids"),1,80,"asset_ids")))
        expect(len(set(assets))==len(assets),"duplicate shot asset ID")
        action_text=text_key(shot.get("visual_action"))
        result_text=text_key(shot.get("visible_result"))
        expect(action_text!=result_text,"scene action and result labels must differ")
        fields(beat,BEAT_FIELDS,"shot beat")
        expect(token(beat["shot_id"],"beat shot ID")==ident,"beat order/ID does not match scene shot")
        roles=bounded_list(beat["roles"],1,len(ROLES),"roles")
        expect(all(type(r) is str and r in ROLES for r in roles) and len(set(roles))==len(roles),"unknown or repeated role")
        expect(len(set(roles)&{"problem","action","result","cta"})<=1,"problem/action/result/CTA require separate shot beats")
        scale=beat["scale"]
        expect(type(scale) is str and scale in SCALES,"unknown shot scale")
        expect(kind=="app_ad" or scale!="ui_detail","UI detail only in app-ad storyboard")
        thread=token(beat["thread"],"story thread")
        before=token(beat["input_token"],"input state")
        action=token(beat["action_token"],"visual action token")
        result=token(beat["result_token"],"visible result token")
        expect(action!=result,"declared action/result tokens must differ")
        expect(before!=result,"declared beat must reveal a changed result state")
        signature=(assets,camera,scale,action,result)
        text_signature=(assets,camera,scale,action_text,result_text)
        expect(signature not in exact_tokens and text_signature not in exact_text,"repeated identical shot signature")
        exact_tokens.add(signature);exact_text.add(text_signature)
        expect(type(beat["cta_overlay"]) is bool,"cta_overlay boolean required")
        hook=beat["hook_frame"]
        if "hook" in roles:
            expect(i==0 and type(hook) is int and start<=hook<end and hook<60,"hook must be first shot and start within first 2 seconds")
        else:
            expect(hook is None,"hook_frame declared without hook role")
        if kind=="cultural":
            expect(not beat["cta_overlay"],"persistent app CTA overlay only allowed for app_ad")
        pairs.append(dict(id=ident,start=start,end=end,camera=camera,scale=scale,roles=set(roles),thread=thread,
                          before=before,result=result,hook=hook,overlay=beat["cta_overlay"]))
    expect(cursor==total,"scene clock does not end at total_frames")
    expect("hook" in pairs[0]["roles"],"first shot missing declared hook")
    expect(len({p["camera"] for p in pairs})>=2,"camera modes all identical")

    # One explicit problem -> action -> result chain, on the same declared thread.
    # State tokens provide a mechanically checkable link, not evidence that a shot actually depicts it.
    chains=[]
    for i,problem in enumerate(pairs):
        if "problem" not in problem["roles"]: continue
        for j in range(i+1,len(pairs)):
            action=pairs[j]
            if "action" not in action["roles"] or action["thread"]!=problem["thread"] or action["before"]!=problem["result"]:continue
            for k in range(j+1,len(pairs)):
                result=pairs[k]
                if "result" not in result["roles"] or result["thread"]!=action["thread"] or result["before"]!=action["result"]:continue
                # Establish spatial context before detail in the action/payoff. A macro hook may
                # precede the establishing shot; the detail itself must reveal new information.
                establish=any(p["scale"] in ESTABLISH and p["thread"]==problem["thread"] for p in pairs[:j+1])
                later_detail=(action["scale"] in DETAILS or result["scale"] in DETAILS)
                if establish and later_detail:chains.append((i,j,k))
    expect(chains,"no linked problem-action-result chain with establishing-to-detail progression")
    active_cta=[i for i,p in enumerate(pairs) if "cta" in p["roles"]]
    first_cta=min(active_cta) if active_cta else len(pairs)
    chains=[chain for chain in chains if chain[2]<first_cta]
    expect(chains,"payoff result must precede active CTA")
    i,j,k=min(chains,key=lambda row:(row[2],row[0],row[1]))
    policy=storyboard["cta_policy"]
    if policy is not None:
        expect(kind=="app_ad","app CTA timing policy only for app_ad")
        fields(policy,CTA_FIELDS,"CTA timing policy")
        earliest=integer(policy["active_earliest_frame"],0,total-1,"CTA earliest")
        latest=integer(policy["active_latest_frame"],earliest,total-1,"CTA latest")
        expect(type(policy["require_persistent_overlay"]) is bool,"CTA overlay policy boolean required")
        expect(active_cta,"active CTA required by app-ad policy")
        expect(all(earliest<=pairs[n]["start"]<=latest for n in active_cta),"active CTA outside declared timing window")
        if policy["require_persistent_overlay"]:
            expect(all(p["overlay"] for p in pairs),"persistent CTA overlay missing at one or more shots")

    review=["Confirm actual first-two-second visual hook; declaration is not proof.",
            "Watch causal before/action/after shots; verify semantic tokens match visible action and result.",
            "Inspect actual framing, shot variety, motion, captions/audio, safety, source rights and factual accuracy.",
            "Confirm payoff arrives before active CTA and that passive overlay does not obscure subject."]
    if kind=="app_ad" and policy is None:
        review.append("CTA timing contract undeclared: obtain explicit app-ad CTA direction before production.")
    return {"status":"PASS_STRUCTURE_ONLY","render_ready":False,"publication_ready":False,
            "human_review_required":review,"shots":len(shots),"fps":30,"frames":total,
            "hook_frame":pairs[0]["hook"],"causal_chain":[pairs[n]["id"] for n in (i,j,k)],
            "payoff_complete_frame":pairs[k]["end"],"first_active_cta_frame":pairs[first_cta]["start"] if active_cta else None,
            "passive_overlay_shots":sum(p["overlay"] for p in pairs),
            "cta_timing_policy_checked":policy is not None,"scene_clock":"half-open frame intervals",
            "input_sha256":hashlib.sha256(json.dumps({"scene_plan":scene_plan,"storyboard":storyboard},sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()).hexdigest()}

if __name__=="__main__":
    try:
        payload=parse_payload(sys.stdin.buffer.read(MAX_BYTES+1))
        print(json.dumps(preflight(payload["scene_plan"],payload["storyboard"]),indent=2))
    except (StoryboardError,ValueError,TypeError,OverflowError) as exc:
        print(json.dumps({"status":"REJECTED","reason":str(exc),"render_ready":False,"publication_ready":False}))
        sys.exit(1)

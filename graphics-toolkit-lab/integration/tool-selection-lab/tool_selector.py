"""Original metadata-only tool selector; no imports/runs from caller-supplied providers."""
from __future__ import annotations
import math
import re
from statistics import median

TOKEN=re.compile(r"[A-Za-z][A-Za-z0-9_.-]{0,63}\Z")
SHA=re.compile(r"[0-9a-f]{64}\Z")
# Fixed registry. Status is deliberately distinct from production authorization.
PROVIDERS={
 "live-camera":("LIVE_BASELINE","Existing Three camera authoring in per-scene compositions","Three MIT"),
 "camera-framing-lab":("LAB_MEASURED","841 numerical samples; six real 540x960 color-ID stills show fixed camera clips, planned does not","Original + Three MIT"),
 "composition-fill-lab":("LAB_MEASURED","Area-union/anchor/caption numerical fixtures only; not silhouette","Original"),
 "live-frame-clock":("LIVE_BASELINE","Givemotion frame-exact scene timeline/HTML layer authoring","Givemotion MIT"),
 "absolute-path-lab":("LAB_MEASURED","2,002 numerical path seeks; exact replay; no rendered-path comparison","Original"),
 "anime-seek-lab":("LAB_MEASURED","Pinned subset 15,046 plain-object seeks, zero order error; no browser/visual integration","MIT subset"),
 "live-three-assets":("LIVE_BASELINE","Existing parametric Three meshes / approved local art","Three MIT + per-asset provenance"),
 "asset-topology-lab":("LAB_MEASURED","Original mesh preflight, not full Boolean engine","Original"),
 "sculta-manifold-hold":("SOURCE_ONLY","Pinned analytic/header references only; native solid Boolean runtime not qualified","MIT / Apache-2.0; dependency audit pending"),
 "gltf-opt-hold":("SOURCE_ONLY","Pinned transform source closure, missing runtime/dependencies","MIT; dependency audit pending"),
 "live-material":("LIVE_BASELINE","Existing Three PBR materials and procedural environment","Three MIT"),
 "pbr-studio-lab":("LAB_MEASURED","One controlled D/E still pair; combined rig/material change, no causal speed claim","Original + Three MIT"),
 "filament-reference":("SOURCE_ONLY","BRDF/IBL shader reference; not a standalone shader closure; Three already has BRDF","Apache-2.0"),
 "live-compositor":("LIVE_BASELINE","Givemotion browser scene capture and FFmpeg assembly","MIT / external FFmpeg build-specific license"),
 "raw-pipe-lab":("LAB_MEASURED","108x192 synthetic fixture raw versus PNG, exact encoded bytes; no native throughput result","Original + external FFmpeg"),
 "hyperframes-hold":("SOURCE_ONLY","Pinned timing source contracts, full renderer/runtime gate not passed","Apache-2.0 framework; transitive review"),
 "live-edit":("LIVE_BASELINE","overlay_stack, scene_isolation, photo_visibility and caption regions","Original"),
 "lottie-path-hold":("SOURCE_ONLY","Pinned 2D path sources, no execution qualification","MIT"),
 "live-voice":("LIVE_BASELINE","Kokoro am_michael selected in owner workflow; encoded AAC/ASR gate remains required","Kokoro model license/voice provenance required"),
 "pocket-voice-hold":("UNQUALIFIED","Owner allowed in principle; actual model/voice/rights/CPU and matched audio proof not established","Unverified"),
 "live-audio-mux":("LIVE_BASELINE","Prepared audio + FFmpeg loudnorm/ASR/ASS/mux clock; no extra music","External FFmpeg/Libass build & Foley provenance"),
 "live-qa":("LIVE_BASELINE","Mechanical FFprobe, motion/blank/caption/audio guards; no aesthetic proof","Original + OpenCV/FFmpeg licenses"),
 "live-human-review":("LIVE_BASELINE","Actual owner/independent visual review; metadata scores are not proof","Human review, no tool dependency"),
 "vision-review-hold":("UNQUALIFIED","Vision must actually be available, authorized & budgeted; human review still required","Service, cost unknown"),
 "live-orchestrator":("LIVE_BASELINE","reel_cycle/render_once receipt/strict motion; no publisher authorization","Original local automation"),
 "shot-cache-lab":("LAB_MEASURED","Immutable cache and single-flight proof; tiny fixture one render, not a distributed lock","Original"),
 "segment-reuse-lab":("LAB_MEASURED","Native exact segment fixture reuse; no general reel evidence","Original + external FFmpeg"),
}
ROUTES={
 ("camera","hero_framing"):("live-camera",("camera-framing-lab","composition-fill-lab")),
 ("motion","deterministic_motion"):("live-frame-clock",("anime-seek-lab",)),
 ("motion","path_motion"):("live-frame-clock",("absolute-path-lab",)),
 ("assets","geometry_validation"):("live-three-assets",("asset-topology-lab","sculta-manifold-hold")),
 ("assets","solid_boolean"): (None,("sculta-manifold-hold",)),
 ("assets","glb_optimization"): (None,("gltf-opt-hold",)),
 ("materials","physical_surface"):("live-material",("pbr-studio-lab","filament-reference")),
 ("compositing","scene_capture"):("live-compositor",("hyperframes-hold",)),
 ("compositing","frame_assembly"):("live-compositor",("raw-pipe-lab",)),
 ("editing","transitions_masks"):("live-edit",("absolute-path-lab","lottie-path-hold")),
 ("audio","male_tts"):("live-voice",("pocket-voice-hold",)),
 ("audio","audio_caption_mux"):("live-audio-mux",()),
 ("qa","mechanical_review"):("live-qa",()),
 ("qa","visual_semantic_review"):("live-human-review",("vision-review-hold",)),
 ("orchestration","render_cache"):("live-orchestrator",("shot-cache-lab","segment-reuse-lab")),
 ("orchestration","publication"): (None,()),
}
REQUEST_FIELDS={"function","capability","objective","fixture","max_wall_seconds","max_peak_rss_mb","min_gain_percent"}
FIXTURE_FIELDS={"input_sha256","settings_sha256","width","height","fps","frames"}
RECEIPT_FIELDS={"baseline","candidate","function","capability","fixture","source_sha256","runtime_sha256",
                "baseline_wall_s","candidate_wall_s","candidate_peak_rss_mb","quality","actual_review",
                "mechanical_pass","zero_sev0","safety_review","license_review","cpu_only","zero_cost"}
ALTERNATIVES={"anime-seek-lab","hyperframes-hold","raw-pipe-lab","pocket-voice-hold"}
class SelectorError(ValueError):
    pass
def require(ok,msg):
    if not ok: raise SelectorError(msg)
def fields(value,keys,label):
    require(type(value) is dict and len(value)==len(keys) and set(value)==keys,f"{label}: unexpected fields")
def valid_id(value):return type(value) is str and TOKEN.fullmatch(value) is not None
def digest(value):return type(value) is str and SHA.fullmatch(value) is not None
def number(value,lo,hi):
    return type(value) in (int,float) and lo<=value<=hi and math.isfinite(value)
def fixture(value):
    fields(value,FIXTURE_FIELDS,"fixture")
    require(digest(value["input_sha256"]) and digest(value["settings_sha256"]),"fixture hash invalid")
    require(all(type(value[k]) is int for k in ("width","height","fps","frames")),"fixture numbers must be integers")
    require(1<=value["width"]<=1080 and 1<=value["height"]<=1920 and value["fps"]==30 and 1<=value["frames"]<=1800,"fixture bounds/30fps")
def descriptor(pid):
    status,evidence,license=PROVIDERS[pid]
    return {"id":pid,"status":status,"recorded_evidence":evidence,"license_scope":license}
def samples(values):
    require(type(values) is list and 3<=len(values)<=10 and all(number(v,.000001,86400) for v in values),"receipt requires 3..10 measured wall times")
    return median(values)
def receipt_check(row,request,baseline,candidate):
    fields(row,RECEIPT_FIELDS,"comparison receipt")
    if (row["baseline"],row["candidate"],row["function"],row["capability"])!=(baseline,candidate,request["function"],request["capability"]):
        return None
    fixture(row["fixture"])
    if row["fixture"]!=request["fixture"]:return {"status":"HOLD_FIXTURE_MISMATCH"}
    require(digest(row["source_sha256"]) and digest(row["runtime_sha256"]),"receipt pin invalid")
    b=samples(row["baseline_wall_s"]);c=samples(row["candidate_wall_s"])
    require(number(row["candidate_peak_rss_mb"],.001,1e6),"RSS invalid")
    require(type(row["quality"]) is str and row["quality"] in {"better","equal","worse"},"unknown quality assessment")
    boolean_gates=("actual_review","mechanical_pass","zero_sev0","safety_review","license_review","cpu_only","zero_cost")
    require(all(type(row[k]) is bool for k in boolean_gates),"receipt gates must be booleans")
    if not all(row[k] for k in boolean_gates):return {"status":"HOLD_FAILED_EVIDENCE_GATE"}
    if c>request["max_wall_seconds"] or row["candidate_peak_rss_mb"]>request["max_peak_rss_mb"]:
        return {"status":"HOLD_BUDGET_EXCEEDED","median_wall_s":c}
    gain=100*(1-c/b)
    good=(row["quality"]=="better" if request["objective"]=="quality"
          else row["quality"] in {"equal","better"} and gain>=request["min_gain_percent"])
    if not good:return {"status":"HOLD_NO_REQUIRED_IMPROVEMENT","gain_percent":gain,"quality":row["quality"]}
    return {"status":"LAB_PROMOTION_REVIEW_REQUIRED","gain_percent":gain,"candidate_median_wall_s":c,
            "baseline_median_wall_s":b,"quality":row["quality"],"receipt_source_sha256":row["source_sha256"],
            "receipt_runtime_sha256":row["runtime_sha256"]}

def select_tool(request, trusted_comparisons=()):
    """Return an advisory plan, never a launcher or command.

    trusted_comparisons MUST come from a separately authenticated evidence ledger;
    request-supplied receipts are not accepted. This function does not authenticate
    that ledger. Tests use synthetic rows only; they do not qualify actual tools.
    """
    fields(request,REQUEST_FIELDS,"request")
    require(valid_id(request["function"]) and valid_id(request["capability"]),"unknown function or capability")
    route=(request["function"],request["capability"])
    require(route in ROUTES,"unknown function or capability")
    require(type(request["objective"]) is str and request["objective"] in {"quality","throughput"},"invalid objective")
    fixture(request["fixture"])
    require(number(request["max_wall_seconds"],.001,86400) and number(request["max_peak_rss_mb"],.001,1e6),"positive finite CPU/RSS budget required")
    require(number(request["min_gain_percent"],0,100),"invalid gain threshold")
    require(type(trusted_comparisons) in (tuple,list) and len(trusted_comparisons)<=32,"bounded trusted comparison rows required")
    baseline,alternatives=ROUTES[route]
    out={"function":route[0],"capability":route[1],"preferred":descriptor(baseline) if baseline else None,
         "alternatives":[],"execution_authorized":False,"production_activation":False,"publication_authorized":False,
         "note":"Baseline preference is not evidence that this exact fixture meets quality or budget; original pipeline gates remain."}
    for pid in alternatives:
        entry=descriptor(pid)
        entry["relationship"]="alternative for this function" if pid in ALTERNATIVES else "complementary function; not full-stack replacement"
        if entry["status"] in {"SOURCE_ONLY","UNQUALIFIED"}:
            entry["decision"]="HOLD_SOURCE_OR_RUNTIME_NOT_QUALIFIED"
        elif not baseline:
            entry["decision"]="HOLD_NO_FUNCTIONAL_BASELINE"
        else:
            matched=[r for r in trusted_comparisons if type(r) is dict and r.get("candidate")==pid and r.get("function")==route[0] and r.get("capability")==route[1]]
            require(len(matched)<=1,"ambiguous trusted comparison receipts")
            assessment=receipt_check(matched[0],request,baseline,pid) if matched else None
            entry["decision"]="LAB_COMPARISON_NEEDED" if assessment is None else assessment["status"]
            if assessment:entry["comparison"]=assessment
        out["alternatives"].append(entry)
    out["status"]="BASELINE_PLAN_ONLY" if baseline else "HOLD_NO_VERIFIED_PROVIDER"
    return out

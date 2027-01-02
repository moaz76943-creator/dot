"""Data-only shot-ledger repetition diagnostic; no creative approval or media."""
from fractions import Fraction
import re
SHA=re.compile(r"[0-9a-f]{64}\Z")
LABEL=re.compile(r"[A-Za-z0-9_.:-]{1,80}\Z")
UNIT=1000000
# Descriptive similarity grouping, not a gate or aesthetic threshold.
NEAR_CROP=Fraction(9,10)


def need(ok,reason):
    if not ok:raise ValueError(reason)


def fields(x,keys):
    return type(x) is dict and len(x)==len(keys) and set(x)==set(keys)


def digest(x):
    return type(x) is str and len(x)==64 and SHA.fullmatch(x) is not None


def label(x):
    return type(x) is str and len(x)<=80 and LABEL.fullmatch(x) is not None


def integer(x,lo,hi):
    return type(x) is int and lo<=x<=hi


def crop(x):
    return (type(x) is list and len(x)==4 and all(integer(v,0,UNIT) for v in x)
            and x[0]<x[2] and x[1]<x[3])


def area(x):
    return (x[2]-x[0])*(x[3]-x[1])


def iou(a,b):
    inter=max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))
    return Fraction(inter,area(a)+area(b)-inter)


def check(r):
    try:return _check(r)
    except (ValueError,TypeError,KeyError,OverflowError) as exc:
        return dict(status="HOLD",reason=str(exc) if type(exc) is ValueError and
                    str(exc).startswith("E_") else "E_INVALID",
                    production_approval=False,semantic_review_required=True)


def _check(r):
    need(fields(r,("source_sha256","ledger_sha256","frames","fps","attestations","shots")) and
         digest(r["source_sha256"]) and digest(r["ledger_sha256"]) and
         r["source_sha256"]!=r["ledger_sha256"],"E_SCHEMA")
    att=("source_shot_coverage_verified","base_asset_identity_verified",
         "declared_camera_crop_pose_source_verified")
    need(fields(r["attestations"],att) and all(r["attestations"][k] is True for k in att),
         "E_PROVENANCE")
    f=r["fps"];n=r["frames"]
    need(type(f) is list and len(f)==2 and all(integer(x,1,100000) for x in f)
         and integer(n,1,10000000),"E_CLOCK")
    fps=Fraction(*f);need(10<=fps<=120,"E_CLOCK")
    shots=r["shots"]; need(type(shots) is list and 1<=len(shots)<=128,"E_SHOTS")
    cursor=0;ids=set(); dwell={}; runs=[]; repeated=[]; unknown=[]; prev=None
    for s in shots:
        need(fields(s,("id","frame_range","base_sha256","camera_family","crop_mode","crop_box",
                       "subject_id","pose_start_sha256","pose_end_sha256","trajectory_sha256",
                       "action_id","semantic_relation","continuity_group","semantic_review")),
             "E_SHOT_SCHEMA")
        bounds=s["frame_range"]
        need(label(s["id"]) and s["id"] not in ids and type(bounds) is list and len(bounds)==2
             and integer(bounds[0],0,n) and integer(bounds[1],0,n) and
             bounds[0]==cursor<bounds[1] and digest(s["base_sha256"]),"E_COVERAGE")
        ids.add(s["id"]);count=bounds[1]-bounds[0];cursor=bounds[1]
        need(s["camera_family"] is None or label(s["camera_family"]),"E_CAMERA")
        need(s["crop_mode"] in ("FIXED","DYNAMIC","UNKNOWN") and
             (crop(s["crop_box"]) if s["crop_mode"]=="FIXED" else s["crop_box"] is None),
             "E_CROP")
        need(s["subject_id"] is None or label(s["subject_id"]),"E_SUBJECT")
        for key in ("pose_start_sha256","pose_end_sha256","trajectory_sha256"):
            need(s[key] is None or (s["subject_id"] is not None and digest(s[key])),"E_POSE")
        need(s["action_id"] is None or label(s["action_id"]),"E_ACTION")
        need(s["semantic_relation"] in ("NEW_ACTION","CONTINUITY","REPRISE","UNKNOWN")
             and s["semantic_review"] in ("INDEPENDENTLY_REVIEWED","DECLARED_ONLY","UNKNOWN")
             and (s["continuity_group"] is None or label(s["continuity_group"])),
             "E_SEMANTIC")
        if s["semantic_relation"]=="CONTINUITY":
            need(s["continuity_group"] is not None,"E_CONTINUITY")
        if s["semantic_relation"]!="UNKNOWN":
            need(s["action_id"] is not None,"E_ACTION")
        if s["camera_family"] is None or s["crop_mode"]!="FIXED" or s["trajectory_sha256"] is None:
            unknown.append(s["id"])
        base=s["base_sha256"];d=dwell.setdefault(base,{"frames":0,"shots":0})
        d["frames"]+=count;d["shots"]+=1
        if prev is None or prev["base_sha256"]!=base:
            runs.append(dict(base_sha256=base,frame_range=bounds[:],shots=[s["id"]]))
        else:
            runs[-1]["frame_range"][1]=bounds[1];runs[-1]["shots"].append(s["id"])
        prev=s
    need(cursor==n,"E_COVERAGE")
    for i,a in enumerate(shots):
        for b in shots[i+1:]:
            same_base=a["base_sha256"]==b["base_sha256"]
            same_camera=(a["camera_family"] is not None and a["camera_family"]==b["camera_family"])
            near_crop=None
            if same_base and same_camera and a["crop_mode"]==b["crop_mode"]=="FIXED":
                near_crop=iou(a["crop_box"],b["crop_box"])
            same_subject=a["subject_id"] is not None and a["subject_id"]==b["subject_id"]
            same_trajectory=same_subject and a["trajectory_sha256"] is not None and a["trajectory_sha256"]==b["trajectory_sha256"]
            same_start_end=(same_subject and a["pose_start_sha256"] is not None and a["pose_end_sha256"] is not None
                            and a["pose_start_sha256"]==b["pose_start_sha256"] and a["pose_end_sha256"]==b["pose_end_sha256"])
            exact_crop=near_crop==1
            near_setup=near_crop is not None and near_crop>=NEAR_CROP
            if not (same_base or exact_crop or near_setup or same_trajectory or same_start_end):
                continue
            independent=(a["semantic_review"]==b["semantic_review"]=="INDEPENDENTLY_REVIEWED")
            known_action=a["action_id"] is not None and b["action_id"] is not None
            continuity=(b["semantic_relation"]=="CONTINUITY" and a["continuity_group"] is not None
                        and a["continuity_group"]==b["continuity_group"])
            relation=("REVIEWED_CONTINUITY" if independent and continuity else
                      "REVIEWED_DIFFERENT_ACTION" if independent and known_action and a["action_id"]!=b["action_id"]
                       and b["semantic_relation"]=="NEW_ACTION" else
                      "REVIEWED_REPRISE" if independent and b["semantic_relation"]=="REPRISE" else
                      "DECLARED_DIFFERENT_ACTION_ONLY" if known_action and a["action_id"]!=b["action_id"] else
                      "SAME_DECLARED_ACTION_OR_UNKNOWN")
            repeated.append(dict(shots=[a["id"],b["id"]],same_base=same_base,same_camera_family=same_camera,
                                 fixed_crop_iou=str(near_crop) if near_crop is not None else None,
                                 near_same_setup=near_setup,exact_fixed_crop=exact_crop,
                                 exact_declared_trajectory=same_trajectory,
                                 same_declared_pose_endpoints=same_start_end,semantic_relation=relation))
    for d in dwell.values():
        d["share"]=str(Fraction(d["frames"],n)); d["seconds"]=str(Fraction(d["frames"],1)/fps)
    for run in runs:
        run["frames"]=run["frame_range"][1]-run["frame_range"][0]
        run["seconds"]=str(Fraction(run["frames"],1)/fps)
    return dict(status="ADVISORY_SETUP_LEDGER_ONLY",production_approval=False,
                semantic_review_required=True,dwell=dwell,base_runs=runs,
                repeated_pairs=repeated,unknown_visual_identity_details=unknown,
                near_crop_iou_threshold=str(NEAR_CROP),
                interpretation="BASE_USAGE_IS_NOT_PIXEL_SIMILARITY_OR_CREATIVE_FAILURE")

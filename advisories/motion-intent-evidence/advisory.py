"""Motion intent vs independently witnessed pixels; no rendering/inference."""
from fractions import Fraction
import re

SHA = re.compile(r"[0-9a-f]{64}\Z")
MAX_SAMPLES = 256
# All spatial values are integer millionths of frame axes, not pixels.
UNIT = 1_000_000
MATCH_TOL = 8_000
LOCAL_MIN = 25_000
MAX_CADENCE = Fraction(1,5)
MIN_ACTIVE = Fraction(3,5)
MAX_INACTIVE = Fraction(7,20)


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def fields(x, keys):
    return type(x) is dict and len(x)==len(keys) and set(x)==set(keys)


def sha(x):
    return type(x) is str and len(x)==64 and SHA.fullmatch(x) is not None


def integer(x,lo,hi):
    return type(x) is int and lo<=x<=hi


def vec(x,n,lo,hi):
    return type(x) is list and len(x)==n and all(integer(v,lo,hi) for v in x)


def xy(x):
    return vec(x,2,0,UNIT)


def sub(a,b):
    return [a[0]-b[0],a[1]-b[1]]


def norm2(v):
    return sum(x*x for x in v)


def near(a,b,tol=MATCH_TOL):
    return norm2(sub(a,b)) <= tol*tol


def check(r):
    try:
        return _check(r)
    except (ValueError,TypeError,KeyError,OverflowError) as exc:
        return dict(status="HOLD",reason=str(exc) if type(exc) is ValueError and
                    str(exc).startswith("E_") else "E_INVALID",
                    production_approval=False,semantic_review_required=True)


def _check(r):
    need(fields(r,("source_sha256","plan_sha256","projection_receipt_sha256",
                  "pixel_receipt_sha256","frame_clock_receipt_sha256",
                  "shot","fps","pts_time_base","origin_pts","first_frame",
                  "last_frame","frame_size","attestations","entity","reference",
                  "samples")), "E_SCHEMA")
    for key in ("source_sha256","plan_sha256","projection_receipt_sha256",
                "pixel_receipt_sha256","frame_clock_receipt_sha256"):
        need(sha(r[key]),"E_DIGEST")
    need(len({r[k] for k in ("plan_sha256","projection_receipt_sha256",
                             "pixel_receipt_sha256","frame_clock_receipt_sha256")})==4,
         "E_INDEPENDENCE")
    att=("plan_frozen_before_render","exact_decoded_frames_verified",
         "projection_and_camera_verified_independently",
         "actual_pixel_witnesses_verified_independently",
         "same_shot_without_cut_verified","caption_and_wipe_excluded",
         "entity_reference_witnesses_disjoint","source_bindings_verified")
    need(fields(r["attestations"],att) and all(r["attestations"][k] is True for k in att),
         "E_PROVENANCE")
    need(r["shot"]=="CONTINUOUS_SHOT" and r["entity"]=="PHYSICAL_ENTITY_OR_FEATURE"
         and r["reference"]=="STATIONARY_SCENE_FEATURE","E_ROLE")
    need(vec(r["fps"],2,1,100000) and vec(r["pts_time_base"],2,1,1000000)
         and vec(r["frame_size"],2,64,4096),"E_CLOCK_OR_SIZE")
    fps=Fraction(*r["fps"]); tb=Fraction(*r["pts_time_base"])
    rate=1/fps
    need(10<=fps<=120 and 0<tb<=rate,"E_CLOCK_OR_SIZE")
    first,last=r["first_frame"],r["last_frame"]; origin=r["origin_pts"]
    need(integer(origin,-10**12,10**12) and integer(first,0,10000000)
         and integer(last,first+1,10000000) and (last-first+1)*rate<=60,
         "E_SHOT_RANGE")
    samples=r["samples"]
    need(type(samples) is list and 4<=len(samples)<=MAX_SAMPLES,"E_SAMPLE_COUNT")
    seen_frames={}; seen_masks={}; prev=None; active=Fraction(0); inactive=Fraction(0); longest=Fraction(0)
    reference_pose=None; diagnostics=[]
    max_area=r["frame_size"][0]*r["frame_size"][1]
    for i,s in enumerate(samples):
        need(fields(s,("frame","pts","frame_sha256","shot_boundary","camera_pose",
                       "entity_pose","reference_pose","entity_projected","previous_entity_pose_projected_now",
                       "reference_projected","entity_witness","reference_witness")),"E_SAMPLE_SCHEMA")
        frame=s["frame"]; pts=s["pts"]
        need(integer(frame,first,last) and integer(pts,-10**12,10**12) and
             (pts-origin)*tb==frame*rate and sha(s["frame_sha256"]),
             "E_FRAME_CLOCK")
        need(s["shot_boundary"]==("START" if i==0 else "END" if i==len(samples)-1 else "INTERIOR"),
             "E_SHOT_BOUNDARY")
        if i==0: need(frame==first,"E_COVERAGE")
        if i==len(samples)-1: need(frame==last,"E_COVERAGE")
        if prev:
            dt=(frame-prev["frame"])*rate
            need(0<dt<=MAX_CADENCE,"E_SAMPLE_GAP")
        need(all(vec(s[k],6,-10**12,10**12) for k in ("camera_pose","entity_pose","reference_pose"))
             and all(xy(s[k]) for k in ("entity_projected","reference_projected")),
             "E_TRANSFORM")
        if reference_pose is None: reference_pose=s["reference_pose"]
        need(s["reference_pose"]==reference_pose,"E_REFERENCE_MOVED")
        if i==0:
            need(s["previous_entity_pose_projected_now"] is None,"E_COUNTERFACTUAL")
        else:
            need(xy(s["previous_entity_pose_projected_now"]),"E_COUNTERFACTUAL")
            if s["camera_pose"]==prev["camera_pose"]:
                need(s["previous_entity_pose_projected_now"]==prev["entity_projected"] and
                     s["reference_projected"]==prev["reference_projected"],
                     "E_COUNTERFACTUAL")
            if s["entity_pose"]==prev["entity_pose"]:
                need(s["previous_entity_pose_projected_now"]==s["entity_projected"],"E_COUNTERFACTUAL")
        witness_key=[]
        for name,projected in (("entity_witness","entity_projected"),("reference_witness","reference_projected")):
            w=s[name]
            need(fields(w,("frame_sha256","mask_sha256","centroid","visible_pixels",
                           "declared_projected_pixels","visibility","origin")) and
                 w["frame_sha256"]==s["frame_sha256"] and sha(w["mask_sha256"]) and
                 xy(w["centroid"]),"E_PIXEL_WITNESS")
            need(w["origin"]=="ACTUAL_RENDERED_PIXEL_MASK_OR_TRACKED_ROI" and
                 w["visibility"]=="INDEPENDENTLY_VERIFIED_VISIBLE" and
                 integer(w["visible_pixels"],16,max_area) and
                 integer(w["declared_projected_pixels"],16,max_area) and
                 w["visible_pixels"]<=w["declared_projected_pixels"] and
                 2*w["visible_pixels"]>=w["declared_projected_pixels"],
                 "E_VISIBILITY")
            need(near(w["centroid"],s[projected]),"E_PIXEL_PROJECTION_DISAGREEMENT")
            fingerprint=(tuple(w["centroid"]),w["visible_pixels"])
            digest=w["mask_sha256"]
            need(digest not in seen_masks or seen_masks[digest]==fingerprint,"E_STALE_MASK")
            seen_masks[digest]=fingerprint
            witness_key.append((digest,fingerprint))
        need(witness_key[0][0]!=witness_key[1][0],"E_WITNESS_SEPARATION")
        digest=s["frame_sha256"]
        need(digest not in seen_frames or seen_frames[digest]==tuple(witness_key),"E_FRAME_CONFLICT")
        seen_frames[digest]=tuple(witness_key)
        if prev:
            # Camera-only displacement of previous entity pose projected at new camera.
            # Projection is supplied and independently verified, not fitted from these pixels.
            camera_delta=sub(s["previous_entity_pose_projected_now"],prev["entity_projected"])
            expected_local=sub(s["entity_projected"],s["previous_entity_pose_projected_now"])
            actual_delta=sub(s["entity_witness"]["centroid"],prev["entity_witness"]["centroid"])
            actual_local=sub(actual_delta,camera_delta)
            reference_actual=sub(s["reference_witness"]["centroid"],prev["reference_witness"]["centroid"])
            reference_expected=sub(s["reference_projected"],prev["reference_projected"])
            need(near(reference_actual,reference_expected,2*MATCH_TOL),"E_REFERENCE_PIXEL_DRIFT")
            need(near(actual_local,expected_local,2*MATCH_TOL),"E_LOCAL_PROJECTION_DISAGREEMENT")
            reference_residual=sub(reference_actual,reference_expected)
            relative=sub(actual_local,reference_residual)
            # Remove the measured reference discrepancy as an independent
            # cross-check; no credit solely from global pixel displacement.
            moving=(s["entity_pose"]!=prev["entity_pose"] and
                    norm2(expected_local)>=LOCAL_MIN**2 and norm2(actual_local)>=LOCAL_MIN**2 and
                    norm2(relative)>=LOCAL_MIN**2 and
                    sum(a*b for a,b in zip(relative,expected_local))>0)
            if moving:
                active+=dt; inactive=Fraction(0)
            else:
                inactive+=dt; longest=max(longest,inactive)
            diagnostics.append(dict(frame_pair=[prev["frame"],frame],camera_delta=camera_delta,
                expected_local=expected_local,observed_camera_compensated=actual_local,
                reference_residual=reference_residual,observed_relative=relative,active=moving))
        prev=s
    span=(last-first)*rate
    share=active/span
    result=dict(active_sampled_fraction=str(share),longest_inactive_seconds=str(longest),
                diagnostics=diagnostics,production_approval=False,semantic_review_required=True)
    if share<MIN_ACTIVE or longest>MAX_INACTIVE:
        return dict(status="HOLD",reason="E_LOCAL_MOTION_INSUFFICIENT",**result)
    return dict(status="ADVISORY_INTENT_PIXEL_CONSISTENT",**result)

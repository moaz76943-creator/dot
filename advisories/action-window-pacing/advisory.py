"""A stricter pacing layer over independently verified motion-intent receipts."""
from fractions import Fraction
import re

SHA = re.compile(r"[0-9a-f]{64}\Z")
MAX_WINDOWS = 64
MAX_PAIRS = 256
# Synthetic stricter diagnostic, not permission to alter other gates.
MAX_SAMPLE = Fraction(1,5)
MAX_WEAK = Fraction(7,20)
MAX_ACTION_TAIL = Fraction(1,5)
MAX_REST = Fraction(1,5)
MIN_ACTIVE = Fraction(3,5)


def require(x, reason):
    if not x: raise ValueError(reason)


def fields(x,keys):
    return type(x) is dict and len(x)==len(keys) and set(x)==set(keys)


def digest(x):
    return type(x) is str and len(x)==64 and SHA.fullmatch(x) is not None


def integer(x,lo,hi):
    return type(x) is int and lo<=x<=hi


def vector(x):
    return type(x) is list and len(x)==2 and all(integer(v,-2000000,2000000) for v in x)


def check(r):
    try:return _check(r)
    except (ValueError,TypeError,KeyError,OverflowError) as exc:
        return dict(status="HOLD",reason=str(exc) if type(exc) is ValueError and
                    str(exc).startswith("E_") else "E_INVALID",
                    production_approval=False,semantic_review_required=True)


def _check(r):
    require(fields(r,("source_sha256","intention_sha256","upstream_receipt_sha256",
                    "upstream_status","fps","first_frame","last_frame","attestations","windows")),
            "E_SCHEMA")
    require(all(digest(r[k]) for k in ("source_sha256","intention_sha256",
                                       "upstream_receipt_sha256")) and
            len({r[k] for k in ("source_sha256","intention_sha256","upstream_receipt_sha256")})==3,
            "E_DIGEST")
    # Never upgrade a HOLD from the earlier unchanged motion gate.
    require(r["upstream_status"]=="ALL_ACTION_SHOT_RECEIPTS_ADVISORY_INTENT_PIXEL_CONSISTENT",
            "E_UPSTREAM_HOLD")
    att=("intention_frozen_before_render","same_source_clock_and_frames_verified",
         "unchanged_upstream_action_receipts_independently_verified",
         "action_pairs_copied_exactly_from_receipts","cut_and_rest_labels_predeclared_verified",
         "manual_semantic_review_pending")
    require(fields(r["attestations"],att) and all(r["attestations"][k] is True for k in att),
            "E_PROVENANCE")
    f=r["fps"]; require(type(f) is list and len(f)==2 and all(integer(x,1,100000) for x in f),
                        "E_CLOCK")
    fps=Fraction(*f); require(10<=fps<=120,"E_CLOCK"); frame_dt=1/fps
    first,last=r["first_frame"],r["last_frame"]
    require(integer(first,0,10000000) and integer(last,first+1,10000000) and
            (last-first)*frame_dt<=60,"E_RANGE")
    windows=r["windows"]
    require(type(windows) is list and 1<=len(windows)<=MAX_WINDOWS,"E_WINDOWS")
    cursor=first; consecutive=longest=active_total=Fraction(0); action_count=0
    detail=[]; prev_role=None; prior_shot=None; cut_pending=False
    for w in windows:
        require(fields(w,("role","shot_id","interval","intended_motion","planned_endpoint_delta",
                         "receipt_sha256","pairs")),"E_WINDOW_SCHEMA")
        role=w["role"]; idx=w["interval"]; sid=w["shot_id"]
        require(type(role) is str and role in ("ACTION","REST","CUT") and
                type(idx) is list and len(idx)==2 and integer(idx[0],first,last) and
                integer(idx[1],first,last) and idx[0]==cursor<idx[1] and
                integer(sid,0,1000000) and digest(w["receipt_sha256"]),"E_WINDOW_ORDER")
        span=(idx[1]-idx[0])*frame_dt; cursor=idx[1]
        if role=="CUT":
            require(prior_shot is not None and sid==prior_shot and not cut_pending and
                    span==frame_dt,"E_CUT")
            cut_pending=True
        elif prior_shot==None:
            prior_shot=sid
        elif cut_pending:
            require(sid!=prior_shot,"E_CUT")
            prior_shot=sid;cut_pending=False
        else:
            require(sid==prior_shot,"E_UNDECLARED_CUT")
        if role in ("REST","CUT"):
            require(w["intended_motion"]=="NONE" and w["planned_endpoint_delta"]==[0,0]
                    and type(w["pairs"]) is list and len(w["pairs"])==0,
                    "E_REST_OR_CUT_CREDIT")
            if role=="REST":
                require(span<=MAX_REST and prev_role!="REST","E_REST_TOO_LONG")
            consecutive+=span;longest=max(longest,consecutive)
            detail.append(dict(role=role,interval=idx,duration=str(span),active="0"))
            prev_role=role
            continue
        action_count+=1
        require(w["intended_motion"] in ("TRANSLATE_VISIBLE_ENTITY","ROTATE_VISIBLE_FEATURE",
                                          "TRANSLATE_AND_ROTATE_VISIBLE_FEATURE") and
                vector(w["planned_endpoint_delta"]),"E_INTENT")
        pairs=w["pairs"]
        require(type(pairs) is list and 1<=len(pairs)<=MAX_PAIRS,"E_ACTION_PAIRS")
        pc=idx[0]; active=weak=window_longest=Fraction(0); expected=[0,0]
        for pair in pairs:
            require(fields(pair,("frame_pair","expected_local","observed_relative","active")) and
                    type(pair["frame_pair"]) is list and len(pair["frame_pair"])==2 and
                    integer(pair["frame_pair"][0],idx[0],idx[1]) and
                    integer(pair["frame_pair"][1],idx[0],idx[1]) and
                    pair["frame_pair"][0]==pc<pair["frame_pair"][1] and
                    vector(pair["expected_local"]) and vector(pair["observed_relative"]) and
                    type(pair["active"]) is bool,"E_ACTION_PAIR")
            next_frame=pair["frame_pair"][1]; dt=(next_frame-pc)*frame_dt; pc=next_frame
            require(dt<=MAX_SAMPLE,"E_SAMPLE_GAP")
            for j in (0,1):expected[j]+=pair["expected_local"][j]
            if pair["active"]:
                # Prior receipt decides activity; catch an impossible zero/opposite claim.
                require(any(pair["expected_local"]) and any(pair["observed_relative"]) and
                        sum(a*b for a,b in zip(pair["expected_local"],pair["observed_relative"]))>0,
                        "E_FALSE_ACTIVE")
                active+=dt;active_total+=dt;weak=consecutive=Fraction(0)
            else:
                weak+=dt;consecutive+=dt
                window_longest=max(window_longest,weak);longest=max(longest,consecutive)
        require(pc==idx[1] and expected==w["planned_endpoint_delta"],"E_ACTION_COVERAGE_OR_PLAN")
        require(active/span>=MIN_ACTIVE and window_longest<=MAX_WEAK,"E_WEAK_ACTION")
        require(weak<=MAX_ACTION_TAIL,"E_QUIET_ACTION_TAIL")
        detail.append(dict(role=role,interval=idx,active_fraction=str(active/span),
                           longest_weak=str(window_longest),quiet_tail=str(weak)))
        prev_role=role
    require(cursor==last and not cut_pending and action_count>0 and prev_role!="CUT",
            "E_FULL_COVERAGE")
    require(longest<=MAX_WEAK and active_total/((last-first)*frame_dt)>=MIN_ACTIVE,
            "E_GLOBAL_QUIET_OR_LOW_ACTIVITY")
    return dict(status="ADVISORY_ACTION_PACING_CONSISTENT",production_approval=False,
                semantic_review_required=True,longest_weak=str(longest),
                overall_active_fraction=str(active_total/((last-first)*frame_dt)),windows=detail)

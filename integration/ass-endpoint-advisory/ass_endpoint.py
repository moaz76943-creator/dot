"""Data-only narrow ASS end-boundary advisory. Model, not renderer evidence."""
from fractions import Fraction
import math,re

MAX_FRAMES=360
HEX=re.compile(r"[0-9a-f]{64}\Z")
FIELDS={"event_id","event_start_cs","event_end_cs","word_start_ms","word_end_ms",
        "time_base","frame_step_ticks","frames","neighbors"}
FRAME={"pts","duration_ticks","active","alpha_sha256"}
NEIGHBOR={"start_cs","end_cs"}
ID=re.compile(r"[a-z][a-z0-9_-]{0,31}\Z")

class EndpointError(ValueError):pass

def need(v,m):
    if not v:raise EndpointError(m)

def integer(v,lo,hi):
    need(type(v) is int and lo<=v<=hi,"bounded integer required")
    return v

def exact(v,keys):
    need(type(v) is dict and all(type(k) is str for k in v) and set(v)==keys,"missing/unexpected fields")

def interval(v):
    exact(v,NEIGHBOR);a=integer(v["start_cs"],0,60_000);b=integer(v["end_cs"],1,60_000)
    need(a<b,"nonpositive neighbor duration")
    return a*10,b*10

def active(times,a,b):
    # ASS modeled half-open interval; actual library implementation still must be tested.
    return [a<=t<b for t in times]

def hold(reason,**more):
    return {"status":"HOLD_ASS_ENDPOINT_EVIDENCE","reason":reason,**more,
            "proposal_authorized":False,"edit_performed":False,"production_ready":False,
            "overrides_actual_gate":False,"publication_authorized":False,"semantic_approval":False,"actual_renderer_rounding_proven":False}

def inspect(record,*,verified_event_alpha=False,verified_exact_asr=False,verified_neighbors=False):
    """One-frame-late end hypothesis from complete trusted samples and exact word clock.

    Requires explicit independent original event-specific alpha observations,
    observed ASR and complete adjacent-event declarations. Does not infer from
    final opaque RGB or automatically edit ASS.
    """
    if verified_event_alpha is not True or verified_exact_asr is not True or verified_neighbors is not True:
        return hold("independent exact event alpha, ASR and neighbor evidence required")
    try:
        exact(record,FIELDS)
        need(type(record["event_id"]) is str and ID.fullmatch(record["event_id"]) is not None,"invalid event ID")
        s=integer(record["event_start_cs"],0,60_000)
        e=integer(record["event_end_cs"],1,60_000)
        need(s+1<e,"event too short for bounded end adjustment")
        start,end=s*10,e*10
        ws=integer(record["word_start_ms"],0,600_000)
        we=integer(record["word_end_ms"],1,600_000)
        need(ws<we,"invalid observed word interval")
        tb=record["time_base"]
        need(type(tb) is list and len(tb)==2,"exact timebase required")
        num,den=[integer(q,1,10**8) for q in tb]
        need(num<=den,"bounded timebase")
        step=integer(record["frame_step_ticks"],1,10**8)
        display=step*Fraction(num,den)*1000
        need(Fraction(1000,120)<=display<=1000,"bounded native display duration")
        fs=record["frames"]
        need(type(fs) is list and 3<=len(fs)<=MAX_FRAMES,"bounded complete event-window samples required")
        pts=[];obs=[]
        for f in fs:
            exact(f,FRAME);p=integer(f["pts"],0,10**12);integer(f["duration_ticks"],step,step)
            need(p%step==0,"non-native timestamp")
            need(type(f["active"]) is bool,"actual event alpha active boolean required")
            need(type(f["alpha_sha256"]) is str and HEX.fullmatch(f["alpha_sha256"]) is not None,"actual alpha digest required")
            pts.append(p);obs.append(f["active"])
        need(all(b-a==step for a,b in zip(pts,pts[1:])),"missing/duplicate/nonuniform native frames")
        exact_ms=[p*Fraction(num,den)*1000 for p in pts]
        need(exact_ms[-1]<=600_000,"bounded time window")
        need(exact_ms[0]<start and exact_ms[-1]>end,"complete event window plus neighboring samples required")
        # Model of FFmpeg n7.1.x double expression then long long conversion.
        modeled=[math.trunc(p*(float(num)/float(den))*1000.) for p in pts]
        intended=active(exact_ms,start,end)
        current=active(modeled,start,end)
        details={"event_id":record["event_id"],"original_end_cs":e,
                 "intended_active_pts":[p for p,v in zip(pts,intended) if v],
                 "modeled_original_active_pts":[p for p,v in zip(pts,current) if v],
                 "observed_original_active_pts":[p for p,v in zip(pts,obs) if v]}
        if obs!=current:return hold("original alpha does not match rounding hypothesis",**details)
        extra=[i for i,(a,b) in enumerate(zip(intended,current)) if b and not a]
        lost=[i for i,(a,b) in enumerate(zip(intended,current)) if a and not b]
        if len(extra)!=1 or lost:return hold("not one exact late terminal-frame case",**details)
        i=extra[0]
        if exact_ms[i]!=end or modeled[i]!=end-1:
            return hold("extra frame not an exact centisecond endpoint truncated one millisecond early",**details)
        if i==0 or i>=len(pts)-1 or not intended[i-1] or intended[i+1]:
            return hold("missing terminal frame and immediate successor evidence",**details)
        # Sole proposal: reduce ASS endpoint by exactly one centisecond.
        proposed_end=(e-1)*10
        alternate=active(modeled,start,proposed_end)
        alternate_exact=active(exact_ms,start,proposed_end)
        if alternate!=intended or alternate_exact!=intended:
            return hold("one-centisecond proposal changes intended active frame set",**details)
        ix=[j for j,v in enumerate(intended) if v]
        if not ix or any(b-a!=1 for a,b in zip(ix,ix[1:])):
            return hold("no contiguous intended display coverage",**details)
        coverage_start=exact_ms[ix[0]]
        coverage_end=exact_ms[ix[-1]]+display
        # Last displayed frame occupies its entire native frame interval.
        if not coverage_start<=ws<we<=coverage_end:
            return hold("intended displayed frames do not cover full observed word interval",**details)
        ns=record["neighbors"]
        need(type(ns) is list and len(ns)<=8,"bounded complete adjacent event declaration required")
        last_end=None
        for n in ns:
            a,b=interval(n)
            need(last_end is None or a>=last_end,"neighbor overlap/order conflict")
            last_end=b
            need(b<=start or a>=end,"neighbor overlaps target event")
            ne=active(exact_ms,a,b);nm=active(modeled,a,b)
            if ne!=nm or any(x and y for x,y in zip(nm,current)) or any(x and y for x,y in zip(nm,alternate)):
                return hold("adjacent event rounding/overlap conflict",**details)
        return {"status":"BOUNDED_END_ADJUSTMENT_PROPOSAL_ONLY",**details,
                "ambiguous_endpoint_pts":pts[i],
                "exact_endpoint_ms":[exact_ms[i].numerator,exact_ms[i].denominator],
                "modeled_truncated_ms":modeled[i],"proposed_end_cs":e-1,
                "modeled_proposed_active_pts":[p for p,v in zip(pts,alternate) if v],
                "display_coverage_start_ms":[coverage_start.numerator,coverage_start.denominator],
                "display_coverage_end_ms":[coverage_end.numerator,coverage_end.denominator],
                "word_coverage_preserved_in_model":True,
                "requires_independent_actual_after_alpha":True,
                "proposal_authorized":False,"edit_performed":False,"production_ready":False,
                "overrides_actual_gate":False,"publication_authorized":False,"semantic_approval":False,"actual_renderer_rounding_proven":False}
    except EndpointError as exc:
        return hold(str(exc))

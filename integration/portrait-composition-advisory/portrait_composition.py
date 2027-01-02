"""Bounded declared portrait composition geometry; no pixels, I/O or creative approval."""
import re

SCALE=10_000
MAX_FRAMES=60
MAX_SUBJECTS=12
MAX_FEATURES=16
ID=re.compile(r"[a-z][a-z0-9_-]{0,31}\Z")
FRAME=(0,0,SCALE,SCALE)
FRAME_FIELDS={"frame","subjects","features","focal_id","layout","negative_space"}
SUB_FIELDS={"id","role","box"}
FEATURE_FIELDS={"id","subject_id","box"}

class CompositionError(ValueError):
    pass

def need(cond,msg):
    if not cond:
        raise CompositionError(msg)

def integer(v,lo,hi):
    need(type(v) is int and lo<=v<=hi,"bounded integer required")
    return v

def exact(v,fields):
    need(type(v) is dict and all(type(k) is str for k in v) and set(v)==fields,"invalid record fields")

def ident(v):
    need(type(v) is str and ID.fullmatch(v) is not None,"invalid region ID")
    return v

def rect(v,allow_outside=False):
    need(type(v) is list and len(v)==4,"rectangle required")
    lo,hi=(-SCALE,2*SCALE) if allow_outside else (0,SCALE)
    x,y,X,Y=[integer(z,lo,hi) for z in v]
    need(x<X and y<Y,"nonpositive rectangle extent")
    return x,y,X,Y

def intersection(a,b):
    q=(max(a[0],b[0]),max(a[1],b[1]),min(a[2],b[2]),min(a[3],b[3]))
    return q if q[0]<q[2] and q[1]<q[3] else None

def area(r):
    return 0 if r is None else (r[2]-r[0])*(r[3]-r[1])

def contains(a,b):
    return a[0]<=b[0] and a[1]<=b[1] and a[2]>=b[2] and a[3]>=b[3]

def union_area(rects):
    """Exact integer geometric union, no double-counting overlap."""
    rs=[r for r in rects if r is not None]
    if not rs:return 0
    xs=sorted({x for r in rs for x in (r[0],r[2])})
    total=0
    for l,r in zip(xs,xs[1:]):
        intervals=sorted((b[1],b[3]) for b in rs if b[0]<=l and b[2]>=r)
        cov=0
        if intervals:
            y,Y=intervals[0]
            for a,b in intervals[1:]:
                if a>Y:cov+=Y-y;y,Y=a,b
                else:Y=max(Y,b)
            cov+=Y-y
        total+=(r-l)*cov
    return total

def ratio(a,b=SCALE*SCALE):
    return a/b

def analyze_frame(f,safe):
    exact(f,FRAME_FIELDS)
    frame=integer(f["frame"],0,18000)
    layout=f["layout"]
    need(type(layout) is str and layout in ("single_hero","multi_hero_comparison"),"declare layout")
    neg=f["negative_space"]
    need(type(neg) is str and neg in ("none","caption_space","comparison_context","planned_reveal"),"declare intentional negative-space role")
    ss=f["subjects"];ff=f["features"]
    need(type(ss) is list and 1<=len(ss)<=MAX_SUBJECTS,"bounded subjects required")
    need(type(ff) is list and len(ff)<=MAX_FEATURES,"bounded features required")
    subjects={};features={};ids=set()
    for s in ss:
        exact(s,SUB_FIELDS);k=ident(s["id"])
        need(k not in ids,"duplicate region ID");ids.add(k)
        role=s["role"]
        need(type(role) is str and role in ("hero","context"),"invalid subject role")
        subjects[k]=(role,rect(s["box"],True))
    heroes={k:b for k,(role,b) in subjects.items() if role=="hero"}
    need(len(heroes)==1 if layout=="single_hero" else len(heroes)>=2,"layout/hero declarations conflict")
    for x in ff:
        exact(x,FEATURE_FIELDS);k=ident(x["id"]);sid=ident(x["subject_id"])
        need(k not in ids and sid in subjects,"invalid feature ID or parent");ids.add(k)
        b=rect(x["box"],True)
        need(contains(subjects[sid][1],b),"feature outside declared parent")
        features[k]=(sid,b)
    focal=f["focal_id"]
    if focal is not None:
        ident(focal)
        need(focal in heroes or focal in features,"focal must be hero or essential feature")
    visible={k:intersection(b,FRAME) for k,(_,b) in subjects.items()}
    hu=union_area([visible[k] for k in heroes]);su=union_area(list(visible.values()))
    hv=union_area([intersection(b,safe) for b in heroes.values()])
    rows=[];warnings=[]
    if hu < SCALE*SCALE*0.16:warnings.append("LOW_DECLARED_HERO_UNION_OCCUPANCY")
    for k,b in heroes.items():
        v=visible[k];av=area(v);clip=1-ratio(av,area(b))
        if clip>0:warnings.append("HERO_EDGE_CLIPPING:"+k)
        if av<SCALE*SCALE*.04:warnings.append("SMALL_INDIVIDUAL_HERO:"+k)
        rows.append({"id":k,"visible_fraction_of_frame":ratio(av),"clipped_fraction":clip,
                     "safe_fraction_of_visible":ratio(area(intersection(b,safe)),av) if av else 0})
    feat=[]
    for k,(sid,b) in features.items():
        v=intersection(b,FRAME);av=area(v)
        short=min(v[2]-v[0],v[3]-v[1]) if v else 0
        if av<area(b):warnings.append("ESSENTIAL_FEATURE_EDGE_CLIPPING:"+k)
        if not contains(safe,b):warnings.append("ESSENTIAL_FEATURE_OUTSIDE_DECLARED_SAFE_ZONE:"+k)
        if av<SCALE*SCALE*.005 or short<SCALE*.04:warnings.append("SMALL_ESSENTIAL_FEATURE:"+k)
        feat.append({"id":k,"subject_id":sid,"visible_fraction_of_frame":ratio(av),
                     "short_axis_fraction_normalized":short/SCALE,
                     "clipped_fraction":1-ratio(av,area(b))})
    headroom=min((visible[k][1] for k in heroes if visible[k]),default=SCALE)
    # Empty above the hero is geometry only: context might occupy that region.
    visible_top=min((b[1] for b in visible.values() if b),default=SCALE)
    # Treat declared context as intentional framing only when declared explicitly.
    if headroom>=.27*SCALE and visible_top>=.27*SCALE:
        warnings.append("DECLARED_HEADROOM_REVIEW" if neg!="none" else "EXCESS_EMPTY_HEADROOM_REVIEW")
    if focal is None:
        warnings.append("UNKNOWN_NARRATIVE_FOCAL_REGION");focal_fraction=None
    else:
        b=heroes[focal] if focal in heroes else features[focal][1]
        focal_fraction=ratio(area(intersection(b,FRAME)))
        if not contains(safe,b):warnings.append("FOCAL_OUTSIDE_DECLARED_SAFE_ZONE")
    return {"frame":frame,"layout":layout,"negative_space":neg,"focal_id":focal,
            "hero_union_fraction":ratio(hu),"all_subject_union_fraction":ratio(su),
            "hero_union_inside_safe_fraction_of_frame":ratio(hv),
            "hero_top_fraction":headroom/SCALE,"first_declared_content_top_fraction":visible_top/SCALE,
            "focal_box_fraction_of_frame":focal_fraction,
            "heroes":rows,"essential_features":feat,"advisories":warnings}

def inspect(records,*,safe_zone):
    """Inspect explicit sampled frame boxes; no inference of actual subject/feature."""
    safe=rect(safe_zone)
    need(type(records) is list and 1<=len(records)<=MAX_FRAMES,"bounded frame records required")
    rows=[analyze_frame(f,safe) for f in records]
    need(all(a["frame"]<b["frame"] for a,b in zip(rows,rows[1:])),"strict increasing frame samples required")
    return {"status":"DECLARED_PORTRAIT_GEOMETRY_ADVISORY_ONLY","samples":rows,
            "samples_with_advisories":sum(bool(r["advisories"]) for r in rows),
            "visible_contrast":"UNKNOWN_NO_PIXEL_EVIDENCE","actual_identity":"UNKNOWN_DECLARED_BOXES_ONLY",
            "production_ready":False,"semantic_approval":False,"overrides_actual_gate":False,
            "crop_or_edit_performed":False}

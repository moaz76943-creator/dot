"""Original editorial shot-edge contract. No rendering, I/O or tool dispatch."""
from __future__ import annotations
import re
from math import hypot

ROLES=("contrast_hook","cause_detail","mechanism_reveal","result_replay","practical_context")
KEY=re.compile(r"[a-z][a-z0-9_-]{0,63}\Z")
def need(c,msg):
    if not c: raise ValueError(msg)
def obj(v,keys):
    need(type(v) is dict and set(v)==set(keys),"exact record fields")
def key(v):need(type(v) is str and KEY.fullmatch(v) is not None,"bounded opaque identifier")
def integer(v,lo,hi):need(type(v) is int and lo<=v<=hi,"bounded integer required")
def anchor(v):
    # Planned projected subject anchor, not pixel detection. Native 1080x1920.
    obj(v,("subject","state","x","y","width","axis_deg"))
    key(v["subject"]);key(v["state"])
    integer(v["x"],80,1000);integer(v["y"],100,1220)
    integer(v["width"],80,900);integer(v["axis_deg"],-180,180)
    # Width centered at anchor may not clip outside horizontal safe field.
    need(80<=v["x"]-v["width"]/2 and v["x"]+v["width"]/2<=1000,"horizontal anchor fit")

def edge(a,b):
    need(a["subject"]==b["subject"] and a["state"]==b["state"],"match cut changed declared subject/state")
    distance=hypot(a["x"]-b["x"],a["y"]-b["y"])
    ratio=b["width"]/a["width"]
    axis=abs((a["axis_deg"]-b["axis_deg"]+180)%360-180)
    need(distance<=54 and .80<=ratio<=1.25 and axis<=20,"projected match cut discontinuity")
    return dict(displacement_px=round(distance,3),scale_ratio=round(ratio,4),axis_delta_deg=axis)

def validate(plan):
    """Validate five ordered narrative beats, each one to three subshots.
    No claim of actual projected geometry, physical truth, or visual quality.
    """
    obj(plan,("fps","frames","shots"));need(type(plan["fps"]) is int and plan["fps"]==30,"native clock required")
    integer(plan["frames"],720,1050)
    shots=plan["shots"];need(type(shots) is list and 5<=len(shots)<=15,"five beats, one to three subshots each")
    cursor=0;matches=[];ids=set();beat_counts=[0]*len(ROLES);beat_events=[0]*len(ROLES);role_index=0;hook=False
    for i,s in enumerate(shots):
        obj(s,("id","role","start","end","entry","exit","event_start","event_payoff","edge_to_next"))
        key(s["id"]);need(s["id"] not in ids,"duplicate shot id");ids.add(s["id"])
        if s["role"]!=ROLES[role_index]:
            need(role_index+1<len(ROLES) and beat_counts[role_index]>0 and s["role"]==ROLES[role_index+1],"missing or out-of-order narrative beat")
            role_index+=1
        beat_counts[role_index]+=1;need(beat_counts[role_index]<=3,"too many subshots in narrative beat")
        integer(s["start"],cursor,cursor);integer(s["end"],cursor+1,plan["frames"])
        anchor(s["entry"]);anchor(s["exit"])
        need(s["entry"]["subject"]==s["exit"]["subject"],"within-shot anchor swaps subject")
        has_event=s["event_start"] is not None or s["event_payoff"] is not None
        if has_event:
            integer(s["event_start"],s["start"],s["end"]-1)
            integer(s["event_payoff"],s["event_start"]+1,s["end"])
            need(s["entry"]["state"]!=s["exit"]["state"],"declared action did not change state")
            beat_events[role_index]+=1
            if role_index==0 and s["event_start"]<=15 and s["event_payoff"]<=60:hook=True
        else:
            need(s["entry"]["state"]==s["exit"]["state"],"unexplained within-shot state change")
        need(s["edge_to_next"] in ("match_state","deliberate_cutaway") if i<len(shots)-1 else s["edge_to_next"]=="end","invalid edge type")
        cursor=s["end"]
    need(cursor==plan["frames"],"shot interval coverage")
    need(all(1<=n<=3 for n in beat_counts),"missing or out-of-order narrative beat")
    need(all(n>=1 for n in beat_events),"narrative beat missing declared action")
    need(hook,"hook plan misses first .5/2 s")
    for i,s in enumerate(shots[:-1]):
        if s["edge_to_next"]=="match_state":matches.append({"from":s["id"],"to":shots[i+1]["id"],**edge(s["exit"],shots[i+1]["entry"])})
    # The replay must match the physical result to its subsequent useful context.
    result_end=sum(beat_counts[:4])-1
    need(shots[result_end]["edge_to_next"]=="match_state" and len(matches)>=2,"need result-context match and at least two planned matches")
    return dict(status="DECLARED_RECIPE_MATCH_CONTRACT_ONLY",frames=cursor,beats=dict(zip(ROLES,beat_counts)),subshots=len(shots),match_edges=matches,production_ready=False,actual_geometry_verified=False)

"""Original offline integer-frame bridge; inert HTML/data only, no HyperFrames runtime."""
from __future__ import annotations
import hashlib
import html
import json
import re
from decimal import Decimal
from fractions import Fraction
from html.parser import HTMLParser

FPS=30
OUTPUT={"width":1080,"height":1920,"codec":"h264","pix_fmt":"yuv420p","crf":18}
ID=re.compile(r"[A-Za-z][A-Za-z0-9_.-]{0,63}\Z")
WORD=re.compile(r"[A-Za-z0-9][A-Za-z0-9'.,?!:%-]{0,23}\Z")
SHA=re.compile(r"[0-9a-f]{64}\Z")
PLAN={"contract_version","fps","output","total_frames","shots","dependencies","runtime_ids"}
SHOT={"id","profile","start_frame","end_frame","asset_ids","visual_action","visible_result","camera_track","renderer","purpose"}
PROFILES={"macro_3d","mechanism_reveal","comparison_3d","mixed_app_ui","kinetic_editorial","product_reveal"}
CAMERAS={"locked","dolly","orbit","pan","macro_push","tracked"}
PURPOSES={"layout_check","native_review","detail_check"}
class BridgeError(ValueError):pass

def need(ok,message):
    if not ok:raise BridgeError(message)

def unique(pairs):
    d={}
    for k,v in pairs:
        need(k not in d,"duplicate JSON field");d[k]=v
    return d

def parse(payload):
    need(type(payload) in (str,bytes),"bounded JSON text required")
    try:
        need(len(payload)<=1<<20 and (type(payload) is bytes or len(payload.encode("utf-8"))<=1<<20),"JSON size")
        return json.loads(payload,object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(BridgeError("nonfinite JSON")))
    except (ValueError,UnicodeError,RecursionError) as e:raise BridgeError("invalid JSON") from e

def keys(v,allowed):need(type(v) is dict and set(v)==set(allowed),"unexpected or missing fields")
def arr(v,lo,hi):need(type(v) is list and lo<=len(v)<=hi,"array size");return v
def token(v):need(type(v) is str and ID.fullmatch(v) is not None,"invalid ID");return v
def integer(v,lo,hi):need(type(v) is int and lo<=v<=hi,"frame value");return v
def text(v):
    need(type(v) is str and 1<=len(v)<=180 and not any(ord(c)<32 or c in "<>{}`\\" for c in v) and not re.search(r"https?://|file:|/tmp/|\.\./",v,re.I),"descriptive text only")
def distinct(v,lo=1,hi=256):
    x=[token(a) for a in arr(v,lo,hi)];need(len(x)==len(set(x)),"duplicate IDs");return x
def sec(f):
    integer(f,0,1800)
    # Nearest decimal 1e-12 second; integer frame clock remains canonical.
    return format(Decimal(f)/Decimal(FPS),".12f").rstrip("0").rstrip(".") or "0"
def digest(d):return hashlib.sha256(json.dumps(d,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
def timing(start,end,track,kind,dom):
    return {"start_frame":start,"end_frame":end,"frame_count":end-start,"data_start":sec(start),"data_duration":sec(end-start),"track_index":track,"track_kind":kind,"dom_id":dom}
def compile_bridge(plan_payload,caption_payload="[]"):
    p=parse(plan_payload);keys(p,PLAN)
    need(p["contract_version"]=="0.1","contract version")
    need(type(p["fps"]) is int and p["fps"]==FPS,"exact 30fps")
    keys(p["output"],OUTPUT)
    need(p["output"]==OUTPUT and all(type(p["output"][i]) is int for i in ["width","height","crf"]),"native output contract")
    total=integer(p["total_frames"],1,1800)
    deps={}
    for d in arr(p["dependencies"],1,256):
        keys(d,{"id","sha256"});k=token(d["id"]);need(k not in deps,"duplicate dependency")
        need(type(d["sha256"]) is str and SHA.fullmatch(d["sha256"]) is not None,"dependency SHA");deps[k]=d["sha256"]
    rt=distinct(p["runtime_ids"]);need(all(k in deps for k in rt),"runtime declaration missing")
    used=set(rt);seen=set();shots=[];cursor=0
    for i,s in enumerate(arr(p["shots"],1,80)):
        keys(s,SHOT);k=token(s["id"]);need(k not in seen,"duplicate shot");seen.add(k)
        need(type(s["profile"]) is str and s["profile"] in PROFILES,"profile")
        need(type(s["camera_track"]) is str and s["camera_track"] in CAMERAS,"camera track")
        need(type(s["purpose"]) is str and s["purpose"] in PURPOSES,"purpose")
        text(s["visual_action"]);text(s["visible_result"]);need(s["visual_action"].casefold()!=s["visible_result"].casefold(),"distinct action/result")
        route=token(s["renderer"]);assets=distinct(s["asset_ids"]);need(all(k in deps and k not in rt for k in assets),"asset declaration missing")
        used.update(assets)
        a=integer(s["start_frame"],0,total);b=integer(s["end_frame"],1,total)
        need(a==cursor and b>a,"noncontiguous shot frames");cursor=b
        # Keep opaque shot identity and route in data, never route execution or media/HTML injection.
        shots.append(dict(timing(a,b,0,"graphics",f"shot-{i+1:03d}"),shot_id=k,prior_route=route))
    need(cursor==total and used==set(deps),"timeline/dependency closure")
    caps=[];prev=0
    for i,c in enumerate(arr(parse(caption_payload),0,512)):
        keys(c,{"start_frame","end_frame","lines","active_word"})
        a=integer(c["start_frame"],0,total);b=integer(c["end_frame"],1,total)
        need(a>=prev and b>a,"caption overlap/order/timing");prev=b
        lines=arr(c["lines"],1,2);words=[]
        for line in lines:
            arr(line,1,8);need(all(type(w) is str and WORD.fullmatch(w) is not None for w in line),"English plain caption tokens")
            need(len(" ".join(line))<=48,"caption character bound, not glyph proof");words.extend(line)
        active=integer(c["active_word"],0,len(words)-1)
        caps.append(dict(timing(a,b,1,"captions",f"caption-{i+1:03d}"),lines=lines,active_word=active))
    return {"status":"HOLD_RUNTIME_UNQUALIFIED","scope":"inert frame mapping only","source_plan_sha256":digest(p),"fps":FPS,
            "width":1080,"height":1920,"total_frames":total,"duration_seconds":sec(total),"composition_id":"main",
            "shots":shots,"captions":caps,"audio":{"music":False,"voice":"external_not_attached","foley":"external_not_attached"},
            "publish":False,"runtime_executed":False,"actual_render_ready":False}

def _plain_contract(v):
    """Reject non-data Python values before equality or formatting can invoke user code."""
    stack=[(v,0)];nodes=0
    while stack:
        x,depth=stack.pop();nodes+=1
        need(depth<=12 and nodes<=25000,"contract data bound")
        if type(x) is dict:
            need(all(type(k) is str for k in x),"plain string keys");stack.extend((q,depth+1) for q in x.values())
        elif type(x) is list:stack.extend((q,depth+1) for q in x)
        else:need(type(x) in (str,int,bool,type(None)),"non-data contract value")

def validate_contract(c):
    """Do not trust a mutable/forged compiled record, even though fixture is inert."""
    _plain_contract(c)
    keys(c,{"status","scope","source_plan_sha256","fps","width","height","total_frames","duration_seconds","composition_id","shots","captions","audio","publish","runtime_executed","actual_render_ready"})
    need(c["status"]=="HOLD_RUNTIME_UNQUALIFIED" and c["scope"]=="inert frame mapping only" and c["composition_id"]=="main","bridge state")
    need(type(c["source_plan_sha256"]) is str and SHA.fullmatch(c["source_plan_sha256"]) is not None,"plan SHA")
    need(type(c["fps"]) is int and c["fps"]==30 and type(c["width"]) is int and c["width"]==1080 and type(c["height"]) is int and c["height"]==1920,"bridge native clock")
    total=integer(c["total_frames"],1,1800);need(c["duration_seconds"]==sec(total),"duration")
    need(c["publish"] is False and c["runtime_executed"] is False and c["actual_render_ready"] is False,"inert only")
    keys(c["audio"],{"music","voice","foley"});need(c["audio"]["music"] is False and c["audio"]["voice"]==c["audio"]["foley"]=="external_not_attached","no audio in fixture")
    fields={"start_frame","end_frame","frame_count","data_start","data_duration","track_index","track_kind","dom_id"}
    cur=0;ids=set()
    for i,q in enumerate(arr(c["shots"],1,80)):
        keys(q,fields|{"shot_id","prior_route"});a=integer(q["start_frame"],0,total);b=integer(q["end_frame"],1,total)
        need(a==cur and b>a,"shot gap/overlap");cur=b;k=token(q["shot_id"]);token(q["prior_route"]);need(k not in ids,"duplicate shot");ids.add(k)
        need(all(q[x]==v and type(q[x]) is type(v) for x,v in timing(a,b,0,"graphics",f"shot-{i+1:03d}").items()),"shot timing contract")
    need(cur==total,"shot coverage")
    prev=0
    for i,q in enumerate(arr(c["captions"],0,512)):
        keys(q,fields|{"lines","active_word"});a=integer(q["start_frame"],0,total);b=integer(q["end_frame"],1,total)
        need(a>=prev and b>a,"caption overlap");prev=b
        need(all(q[x]==v and type(q[x]) is type(v) for x,v in timing(a,b,1,"captions",f"caption-{i+1:03d}").items()),"caption timing contract")
        count=0
        for line in arr(q["lines"],1,2):
            arr(line,1,8);need(all(type(w) is str and WORD.fullmatch(w) is not None for w in line),"caption plain tokens")
            need(len(" ".join(line))<=48,"caption line");count+=len(line)
        integer(q["active_word"],0,count-1)
    return c

def frame_state(contract,frame):
    """Absolute, order-independent seek. No wall-clock, player, or DOM access."""
    validate_contract(contract);integer(frame,0,contract["total_frames"]-1)
    s=next(x for x in contract["shots"] if x["start_frame"]<=frame<x["end_frame"])
    c=next((x for x in contract["captions"] if x["start_frame"]<=frame<x["end_frame"]),None)
    return {"absolute_frame":frame,"absolute_seconds":sec(frame),"shot_id":s["shot_id"],"local_frame":frame-s["start_frame"],
            "local_seconds":sec(frame-s["start_frame"]),"caption_id":c["dom_id"] if c else None,"active_word":c["active_word"] if c else None}

def sample_keyframes(payload,local_frame):
    """Pure scalar linear interpolation from explicitly provided frame positions."""
    points=arr(parse(payload),2,1800);last=-1;parsed=[]
    for p in points:
        keys(p,{"frame","value"});f=integer(p["frame"],0,1800);need(f>last,"keyframe order");last=f
        v=integer(p["value"],-1000000,1000000);parsed.append((f,v))
    integer(local_frame,parsed[0][0],parsed[-1][0])
    for (a,x),(b,y) in zip(parsed,parsed[1:]):
        if a<=local_frame<=b:return Fraction(x*(b-local_frame)+y*(local_frame-a),b-a)
    raise BridgeError("unresolved keyframe")

def attrs(x):
    return f'id="{x["dom_id"]}" data-start="{x["data_start"]}" data-duration="{x["data_duration"]}" data-track-index="{x["track_index"]}" data-track-kind="{x["track_kind"]}"'
def inert_html(c):
    validate_contract(c)
    root=('<!doctype html><html lang="en"><head><meta charset="utf-8"><style>'
          'html,body{margin:0;background:#15202b}#stage{position:relative;width:1080px;height:1920px;overflow:hidden;isolation:isolate}'
          '.clip{position:absolute}.shot{inset:0;display:grid;place-items:center;background:#203649;color:white;font:64px sans-serif;z-index:0}'
          '.caption{left:80px;right:80px;top:1280px;height:340px;display:grid;place-items:center;text-align:center;'
          'font:bold 94px/1.1 sans-serif;color:white;background:transparent;z-index:10}.active{color:#ffc800}'
          '</style></head><body>'
          f'<div id="stage" data-composition-id="{c["composition_id"]}" data-start="0" data-duration="{c["duration_seconds"]}" data-width="1080" data-height="1920" data-fps="30" data-no-timeline="">')
    shots="".join(f'<section class="clip shot" {attrs(s)}>Timing placeholder {i+1}</section>' for i,s in enumerate(c["shots"]))
    captions=[]
    for x in c["captions"]:
        lines=[];i=0
        for line in x["lines"]:
            spans=[]
            for word in line:
                s=html.escape(word,quote=True);spans.append(f'<span class="active">{s}</span>' if i==x["active_word"] else f'<span>{s}</span>');i+=1
            lines.append(" ".join(spans))
        captions.append(f'<div class="clip caption" {attrs(x)}><div>'+ "<br>".join(lines)+'</div></div>')
    return root+shots+'<div id="caption-layer" data-track-kind="captions">'+"".join(captions)+'</div></div></body></html>'

class FixtureParser(HTMLParser):
    def __init__(self):super().__init__(convert_charrefs=True);self.root=None;self.clips={};self.ids=set()
    def handle_starttag(self,tag,attrs):
        attr=dict(attrs);need(len(attr)==len(attrs),"duplicate HTML attribute")
        need(tag in {"html","head","meta","style","body","div","section","span","br"},"unexpected HTML element")
        need(not any(k.lower().startswith("on") or k.lower() in {"src","href","srcdoc"} for k in attr),"executable or external reference")
        if "id" in attr:
            need(attr["id"] not in self.ids,"duplicate HTML ID");self.ids.add(attr["id"])
        if "data-composition-id" in attr:
            need(self.root is None,"multiple composition roots");self.root=attr
        if "data-track-index" in attr:
            need("clip" in attr.get("class","").split() and "id" in attr,"invalid timed clip");self.clips[attr["id"]]=attr
    def handle_startendtag(self,tag,attrs):self.handle_starttag(tag,attrs)

def verify_fixture(c,source):
    """Static parse only; never executes caller-provided HTML. Exact generated fixture required."""
    need(type(source) is str and len(source)<=1<<20,"bounded HTML")
    need(source==inert_html(c),"not canonical inert fixture")
    p=FixtureParser();p.feed(source);p.close()
    root=p.root;need(root and root["data-composition-id"]=="main" and root["data-fps"]=="30" and "data-no-timeline" in root,"root contract")
    need(root["data-duration"]==c["duration_seconds"] and root["data-width"]=="1080" and root["data-height"]=="1920","root dimensions/duration")
    expected=c["shots"]+c["captions"];need(len(expected)==len(p.clips),"clip count")
    for x in expected:
        a=p.clips[x["dom_id"]]
        need(a["data-start"]==x["data_start"] and a["data-duration"]==x["data_duration"] and a["data-track-index"]==str(x["track_index"]) and a["data-track-kind"]==x["track_kind"],"clip contract")
        need(abs(Decimal(a["data-start"])*FPS-x["start_frame"])<Decimal("0.00000001"),"start drift")
        need(abs(Decimal(a["data-duration"])*FPS-x["frame_count"])<Decimal("0.00000001"),"duration drift")
    return {"status":"STATIC_FIXTURE_CONSISTENT","frames":c["total_frames"],"clips":len(expected),"runtime_executed":False,"publish":False}

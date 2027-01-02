"""Data-only exact same-call libass layer receipt; no native access or reconstruction."""
import hashlib
from fractions import Fraction
import re

MAX_NODES=256
MAX_PIXELS=8_000_000
MAX_ROWS=8192
HEX=re.compile(r"[0-9a-f]{64}\Z")
COMMON={"frame","pts","time_base","timestamp_ms","width","height","pix_fmt",
        "library_api","libass_sha256","track_sha256","settings_sha256","font_sha256",
        "pre_planes","post_planes"}
TRACE=COMMON|{"same_call","nodes","trace_runner_sha256"}
STOCK=COMMON|{"untouched_stock","stock_runner_sha256"}
NODE={"order","type","x","y","w","h","stride","color_rgba","color_opacity",
      "skipped","row_width_bytes","packed_row_bytes","row_sha256","ordered_rows_sha256"}
PLANE={"name","w","h","row_width_bytes","packed_bytes","sha256"}

class ReceiptError(ValueError):
    pass

def need(v,m):
    if not v:raise ReceiptError(m)

def exact(v,fields):
    need(type(v) is dict and all(type(k) is str for k in v) and set(v)==fields,"missing/unexpected fields")

def integer(v,a,b):
    need(type(v) is int and a<=v<=b,"bounded integer required")
    return v

def digest(v):
    need(type(v) is str and HEX.fullmatch(v) is not None,"SHA256 required")
    return v

def digest_sequence(values):
    return hashlib.sha256(b"".join(bytes.fromhex(digest(v)) for v in values)).hexdigest()

def planes(v,w,h):
    need(type(v) is list and len(v)==3,"complete native YUV420 planes required")
    for p,(name,W,H) in zip(v,(("Y",w,h),("U",w//2,h//2),("V",w//2,h//2))):
        exact(p,PLANE)
        need(type(p["name"]) is str and p["name"]==name,"plane order")
        integer(p["w"],W,W);integer(p["h"],H,H)
        integer(p["row_width_bytes"],W,W)
        integer(p["packed_bytes"],W*H,W*H)
        digest(p["sha256"])
    return digest_sequence([p["sha256"] for p in v])

def common(r,fields):
    exact(r,fields)
    integer(r["frame"],0,18000)
    pts=integer(r["pts"],0,10**12)
    tb=r["time_base"]
    need(type(tb) is list and len(tb)==2,"exact timebase required")
    n,d=[integer(t,1,10**8) for t in tb]
    need(n<=d,"timebase exceeds bounded native range")
    ts=pts*Fraction(n,d)*1000
    need(0<=ts<=600_000,"timestamp exceeds bounded clip duration")
    # Narrow nonnegative clock: if FFmpeg's actual converted millisecond differs
    # from exact truncation, this validator holds rather than inventing time.
    integer(r["timestamp_ms"],int(ts),int(ts))
    w=integer(r["width"],16,1080);h=integer(r["height"],16,1920)
    need(w%2==h%2==0,"even raster required")
    need(type(r["pix_fmt"]) is str and r["pix_fmt"]=="yuv420p","native planar yuv420p only")
    integer(r["library_api"],0x01703000,0x01703000)
    for k in ("libass_sha256","track_sha256","settings_sha256"):digest(r[k])
    fonts=r["font_sha256"]
    need(type(fonts) is list and 1<=len(fonts)<=32,"bounded resolved font digests required")
    for f in fonts:digest(f)
    need(len(set(fonts))==len(fonts),"duplicate resolved font digest")
    before=planes(r["pre_planes"],w,h);after=planes(r["post_planes"],w,h)
    return before,after,w,h

def nodes(v,w,h):
    need(type(v) is list and 1<=len(v)<=MAX_NODES,"bounded same-call node list required")
    pixel_sum=row_sum=0;boxes=[];mixed=0;counts={"CHARACTER":0,"OUTLINE":0,"SHADOW":0}
    for i,q in enumerate(v):
        exact(q,NODE);integer(q["order"],i,i)
        t=q["type"]
        need(type(t) is str and t in counts,"unsupported libass node type")
        counts[t]+=1
        a=integer(q["w"],0,w);b=integer(q["h"],0,h)
        x=integer(q["x"],0,w);y=integer(q["y"],0,h)
        need(type(q["skipped"]) is bool and q["skipped"]==(a==0 or b==0),"zero-size node must be skipped")
        rgba=integer(q["color_rgba"],0,0xffffffff)
        opa=integer(q["color_opacity"],0,255)
        need(opa==255-(rgba&255),"libass inverse color alpha mismatch")
        if 0<opa<255:mixed+=1
        stride=integer(q["stride"],0,16384)
        rows=q["row_sha256"]
        need(type(rows) is list,"ordered row hash list required")
        if q["skipped"]:
            integer(q["row_width_bytes"],0,0);integer(q["packed_row_bytes"],0,0)
            need(not rows,"zero-size node must not read bitmap rows")
        else:
            need(x+a<=w and y+b<=h and stride>=a,"clipped node bounds/stride invalid")
            integer(q["row_width_bytes"],a,a)
            integer(q["packed_row_bytes"],a*b,a*b)
            need(len(rows)==b,"one digest per active row required")
            pixel_sum+=a*b;row_sum+=b
            need(pixel_sum<=MAX_PIXELS and row_sum<=MAX_ROWS,"trace row/pixel limits")
            boxes.append((x,y,x+a,y+b,t))
        need(digest(q["ordered_rows_sha256"])==digest_sequence(rows),"ordered row digest mismatch")
    cross=0
    for i,a in enumerate(boxes):
        for b in boxes[i+1:]:
            if a[4]!=b[4] and max(a[0],b[0])<min(a[2],b[2]) and max(a[1],b[1])<min(a[3],b[3]):
                cross+=1
    return {"nodes":len(v),"nonzero_geometry_nodes":len(boxes),"node_type_counts":counts,
            "active_row_count":row_sum,"active_row_bytes":pixel_sum,
            "partial_color_opacity_nodes":mixed,"cross_type_bbox_overlap_pairs":cross}

def hold(reason):
    return {"status":"HOLD_LAYER_RECEIPT","reason":reason,
            "production_ready":False,"semantic_approval":False,"overrides_actual_gate":False,
            "publication_authorized":False,"native_execution_performed":False,
            "exclusive_mask_proven":False}

def compare(trace,stock,*,verified_same_call=False,verified_untouched_stock=False):
    """Compare records only: explicit trusted provenance is not established by parsing."""
    if verified_same_call is not True or verified_untouched_stock is not True:
        return hold("explicit same-call and untouched-stock provenance required")
    try:
        b,a,w,h=common(trace,TRACE);B,A,W,H=common(stock,STOCK)
        need(trace["same_call"] is True and stock["untouched_stock"] is True,"missing origin attestation")
        digest(trace["trace_runner_sha256"]);digest(stock["stock_runner_sha256"])
        for k in COMMON:
            need(trace[k]==stock[k],"trace/stock identity mismatch: "+k)
        need((b,a,w,h)==(B,A,W,H),"native plane digest mismatch")
        info=nodes(trace["nodes"],w,h)
        return {"status":"EXACT_NATIVE_LAYER_RECEIPT_MATCH_ADVISORY_ONLY",**info,
                "native_pre_plane_digest_sequence_sha256":b,"native_post_plane_digest_sequence_sha256":a,"native_changed":b!=a,
                "production_ready":False,"semantic_approval":False,"overrides_actual_gate":False,
                "publication_authorized":False,"native_execution_performed":False,
                "exclusive_mask_proven":False}
    except ReceiptError as exc:
        return hold(str(exc))

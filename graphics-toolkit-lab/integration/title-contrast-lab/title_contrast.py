"""Read-only pre-text pixel contrast and explicit composition geometry; no OCR or render."""
from __future__ import annotations
from dataclasses import dataclass
import math
from typing import Iterable

MAX_PIXELS = 3840 * 2160
MAX_SAMPLES = 32768
MIN_CONTRAST = 4.5
SEVERE_CONTRAST = 3.0
MAX_LOW_FRACTION = .05
MAX_SEVERE_FRACTION = .01
MAX_HARD_OCCLUSION = .005
MAX_CONTENT_OCCLUSION = .05

@dataclass(frozen=True)
class Rect:
    x0: int
    y0: int
    x1: int
    y1: int
    def __post_init__(self):
        if not all(type(x) is int for x in (self.x0,self.y0,self.x1,self.y1)) or self.x0<0 or self.y0<0 or self.x1<=self.x0 or self.y1<=self.y0:
            raise ValueError("nonnegative exclusive integer rectangle required")
    @property
    def width(self): return self.x1-self.x0
    @property
    def height(self): return self.y1-self.y0
    @property
    def area(self): return self.width*self.height
    def contains(self,x,y): return self.x0<=x<self.x1 and self.y0<=y<self.y1
    def contains_rect(self,r): return self.x0<=r.x0 and self.y0<=r.y0 and r.x1<=self.x1 and r.y1<=self.y1

def color(value):
    if not isinstance(value,(list,tuple)) or len(value)!=3 or not all(type(v) is int and 0<=v<=255 for v in value):
        raise ValueError("RGB triplet required")
    return tuple(value)

def alpha(value):
    if type(value) not in (float,int) or not math.isfinite(value) or not 0<=value<=1:
        raise ValueError("alpha outside [0,1]")
    return float(value)

@dataclass(frozen=True)
class Layer:
    rect: Rect
    rgb: tuple
    opacity: float
    def __post_init__(self):
        object.__setattr__(self,"rgb",color(self.rgb))
        object.__setattr__(self,"opacity",alpha(self.opacity))

@dataclass(frozen=True)
class Frame:
    width: int
    height: int
    rgb: bytes
    pretext: bool = True
    def __post_init__(self):
        if any(type(v) is not int or v<=0 for v in (self.width,self.height)) or self.width*self.height>MAX_PIXELS:
            raise ValueError("frame budget")
        if type(self.rgb) is not bytes or len(self.rgb)!=self.width*self.height*3 or type(self.pretext) is not bool:
            raise ValueError("exact RGB bytes and provenance flag required")
    @property
    def bounds(self): return Rect(0,0,self.width,self.height)
    def pixel(self,x,y):
        i=(y*self.width+x)*3
        return tuple(self.rgb[i:i+3])

@dataclass(frozen=True)
class Title:
    rect: Rect
    rgb: tuple
    opacity: float = 1.0
    # One alpha byte per pixel within rect, absolute renderer-generated glyph coverage.
    glyph_mask: bytes | None = None
    backplate: Layer | None = None
    above: tuple[Layer,...] = ()
    def __post_init__(self):
        object.__setattr__(self,"rgb",color(self.rgb))
        object.__setattr__(self,"opacity",alpha(self.opacity))
        if self.glyph_mask is not None and (type(self.glyph_mask) is not bytes or len(self.glyph_mask)!=self.rect.area):
            raise ValueError("glyph mask must match title box pixels exactly")
        if type(self.above) is not tuple or len(self.above)>12 or not all(isinstance(x,Layer) for x in self.above):
            raise ValueError("bounded ordered above-title layers required")
        if self.backplate is not None and not isinstance(self.backplate,Layer):
            raise ValueError("backplate layer invalid")

# WCAG relative luminance, contrast computed on intended final colors. SDR sRGB only.
def linear(v):
    s=v/255
    return s/12.92 if s<=.04045 else ((s+.055)/1.055)**2.4

def lum(rgb):
    return sum(c*linear(v) for c,v in zip((.2126,.7152,.0722),rgb))

def ratio(a,b):
    x,y=sorted((lum(a),lum(b)))
    return (y+.05)/(x+.05)

def blend(fg,bg,a):
    # CSS-like SDR encoded sRGB source-over approximation. Exact linear/HDR compositor may differ.
    return tuple(round(v*a+w*(1-a)) for v,w in zip(fg,bg))

def rect_points(rect,limit=MAX_SAMPLES):
    stride=max(1,math.ceil(math.sqrt(rect.area/limit)))
    for y in range(rect.y0,rect.y1,stride):
        for x in range(rect.x0,rect.x1,stride):
            yield x,y

def title_points(title):
    r=title.rect
    if title.glyph_mask is None:
        yield from rect_points(r)
        return
    # Exclude partially covered anti-aliased edges; inspect deterministic opaque glyph sample.
    mask=title.glyph_mask; active=sum(v>=230 for v in mask)
    if not active:return
    stride=max(1,math.ceil(active/MAX_SAMPLES));k=0
    for i,v in enumerate(mask):
        if v>=230:
            if k%stride==0:yield r.x0+i%r.width,r.y0+i//r.width
            k+=1

def coverage(title,x,y):
    if not title.rect.contains(x,y):return 0.
    if title.glyph_mask is None:return title.opacity
    i=(y-title.rect.y0)*title.rect.width+x-title.rect.x0
    return title.opacity*title.glyph_mask[i]/255

def apply_overlay(pixel,layer,x,y):
    return blend(layer.rgb,pixel,layer.opacity) if layer.rect.contains(x,y) else pixel

def check_regions(frame,title,safe,critical):
    if not frame.bounds.contains_rect(safe) or not frame.bounds.contains_rect(title.rect):
        raise ValueError("title/safe region outside decoded frame")
    layers=tuple(x for x in (title.backplate,*title.above) if x is not None)
    if any(not frame.bounds.contains_rect(x.rect) for x in layers):
        raise ValueError("overlay region outside decoded frame")
    if len(critical)>16 or any(not isinstance(r,Rect) or not frame.bounds.contains_rect(r) for r in critical):
        raise ValueError("critical region budget/geometry")
    issues=[]
    if not safe.contains_rect(title.rect):issues.append("TITLE_SAFE_ZONE")
    if title.backplate and title.backplate.opacity>0 and not safe.contains_rect(title.backplate.rect):issues.append("BACKPLATE_SAFE_ZONE")
    return issues

def audit_title(frame:Frame,title:Title,safe:Rect,critical:Iterable[Rect]=()):
    critical=tuple(critical)
    issues=check_regions(frame,title,safe,critical)
    if not frame.pretext:
        return {"status":"HOLD_PRETEXT_REQUIRED","issues":issues,"reason":"encoded title already in raster; cannot recover underlying background or actual glyph mask"}
    ratios=[];blocked=0
    for x,y in title_points(title):
        bg=frame.pixel(x,y)
        if title.backplate: bg=apply_overlay(bg,title.backplate,x,y)
        fg=blend(title.rgb,bg,coverage(title,x,y))
        transmission=1.
        for layer in title.above:
            if layer.rect.contains(x,y):
                transmission*=1-layer.opacity
                fg=apply_overlay(fg,layer,x,y);bg=apply_overlay(bg,layer,x,y)
        blocked+=transmission<=.05
        ratios.append(ratio(fg,bg))
    if not ratios:return {"status":"HOLD_EMPTY_GLYPH_MASK","issues":issues,"samples":0}
    n=len(ratios);low=sum(r<MIN_CONTRAST for r in ratios)/n;severe=sum(r<SEVERE_CONTRAST for r in ratios)/n;hard=blocked/n
    if low>MAX_LOW_FRACTION:issues.append("LOW_TITLE_CONTRAST")
    if severe>MAX_SEVERE_FRACTION:issues.append("SEVERE_TITLE_CONTRAST")
    if hard>MAX_HARD_OCCLUSION:issues.append("ABOVE_LAYER_HARD_OCCLUSION")
    content=[]
    for region in critical:
        opacity_sum=0.;total=0
        for x,y in rect_points(region):
            trans=1-coverage(title,x,y)
            for layer in (title.backplate,*title.above):
                if layer and layer.rect.contains(x,y):trans*=1-layer.opacity
            opacity_sum+=1-trans;total+=1
        overlap=opacity_sum/total if total else 0.
        content.append(overlap)
    if any(v>MAX_CONTENT_OCCLUSION for v in content):issues.append("CRITICAL_CONTENT_OVERLAP")
    ordered=sorted(ratios)
    return {"status":"FAIL" if issues else ("PASS_SAMPLED_GLYPH_CONTRAST" if title.glyph_mask is not None else "HOLD_NO_GLYPH_MASK"),
            "issues":issues,"coverage_mode":"GLYPH_CORE_MASK" if title.glyph_mask is not None else "CONSERVATIVE_RECT_ONLY",
            "samples":n,"contrast_min":min(ratios),"contrast_p10":ordered[(n-1)//10],"low_fraction":low,"severe_fraction":severe,
            "hard_occlusion_fraction":hard,"critical_content_opacity_fractions":content,
            "limits":{"min_ratio":MIN_CONTRAST,"low_fraction":MAX_LOW_FRACTION,"severe_ratio":SEVERE_CONTRAST,"severe_fraction":MAX_SEVERE_FRACTION,"hard_occlusion_fraction":MAX_HARD_OCCLUSION,"critical_content_opacity_fraction":MAX_CONTENT_OCCLUSION}}

def encoded_adjacent_proxy(frame:Frame,bands:Iterable[Rect],foreground):
    """Diagnostic only: adjacent pixels may suggest unsuitable background, never title proof."""
    if frame.pretext:raise ValueError("proxy intended for already composited raster")
    bands=tuple(bands);fg=color(foreground)
    if not 1<=len(bands)<=8 or any(not frame.bounds.contains_rect(r) for r in bands):
        raise ValueError("proxy bands")
    rs=[ratio(fg,frame.pixel(x,y)) for band in bands for x,y in rect_points(band,4096)]
    low=sum(r<MIN_CONTRAST for r in rs)/len(rs)
    severe=sum(r<SEVERE_CONTRAST for r in rs)/len(rs)
    return {"status":"HOLD_PRETEXT_REQUIRED","risk":"ADJACENT_LOW_CONTRAST" if low>MAX_LOW_FRACTION or severe>MAX_SEVERE_FRACTION else "NO_ADJACENT_LOW_CONTRAST_SEEN", "adjacent_samples":len(rs),"low_fraction":low,"severe_fraction":severe,"contrast_p10":sorted(rs)[(len(rs)-1)//10]}

def audit_sample_set(required_frames, jobs):
    """Require explicit planned sample coverage; never silently skip a declared frame."""
    indices=tuple(required_frames); jobs=tuple(jobs)
    if not 1<=len(indices)<=120 or any(type(i) is not int or i<0 for i in indices) or tuple(sorted(set(indices)))!=indices:
        raise ValueError("required frame indices must be unique, sorted and bounded")
    given=tuple(j[0] for j in jobs)
    if given!=indices:return {"status":"HOLD_MISSING_OR_REORDERED_SAMPLE","required_frames":list(indices),"provided_frames":list(given)}
    rows=[]
    for index,frame,title,safe,critical in jobs:
        rows.append({"frame":index,**audit_title(frame,title,safe,critical)})
    status=("FAIL" if any(r["status"]=="FAIL" for r in rows) else
            "PASS_SAMPLED_TITLE_SEQUENCE" if all(r["status"]=="PASS_SAMPLED_GLYPH_CONTRAST" for r in rows)
            else "HOLD_INCOMPLETE_VISUAL_EVIDENCE")
    return {"status":status,"samples":rows,"full_motion_or_ocr_verified":False}

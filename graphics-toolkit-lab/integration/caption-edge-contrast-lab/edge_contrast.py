"""Original read-only caption edge contrast diagnostics (MIT). No paths/I/O/render.
Input exact decoded pre-caption RGB, final RGB and explicitly declared glyph-mask format.
Pixel radius calibrated only for 540×960 review; no native equivalence claimed.
Every result is advisory/HOLD: geometric/local contrast cannot certify readability.
"""
import numpy as np
from scipy.ndimage import binary_erosion,distance_transform_edt

LUT=np.where(np.arange(256)/255<=.04045,np.arange(256)/255/12.92,((np.arange(256)/255+.055)/1.055)**2.4)
FILL_ALPHA=230;STROKE_ALPHA=160;STROKE_MAX_RGB=90;OUTSIDE_ALPHA=10;PAIR_RADIUS=3.25
FILL_TARGET=4.5;OUTER_TARGET=3.;RESCUE_TARGET=.95

def luminance(rgb):
    return LUT[rgb[...,0]]*.2126+LUT[rgb[...,1]]*.7152+LUT[rgb[...,2]]*.0722

def ratio(a,b):
    return (np.maximum(a,b)+.05)/(np.minimum(a,b)+.05)

def pct(a,q):return None if a.size==0 else round(float(np.percentile(a,q)),6)
def frac(a):return None if a.size==0 else round(float(np.mean(a)),6)

def audit(raw,final,mask,*,mask_format):
    if type(mask_format) is not str or mask_format not in ("premultiplied-on-black","straight-rgba"):raise ValueError("explicit supported mask_format required")
    if any(type(x) is not np.ndarray or x.dtype!=np.uint8 or x.ndim!=3 for x in (raw,final,mask)):raise ValueError('uint8 H×W arrays required')
    if raw.shape!=final.shape or mask.shape[:2]!=raw.shape[:2] or raw.shape[2]!=3 or mask.shape[2]!=4:raise ValueError('aligned RGB/RGBA required')
    h,w=raw.shape[:2]
    if not (1<=h<=2160 and 1<=w<=2160 and h*w<=5_000_000):raise ValueError('bounded frame required')
    a=mask[...,3]
    if mask_format=="premultiplied-on-black" and np.any(mask[...,:3]>a[...,None]):raise ValueError("premultiplied mask RGB exceeds alpha")
    ys,xs=np.nonzero(a>OUTSIDE_ALPHA)
    if not len(xs):return {'status':'HOLD_NO_GLYPH_MASK','mask_pixels':0,'production_ready':False}
    bbox=[int(xs.min()),int(ys.min()),int(xs.max()),int(ys.max())];x0=max(0,bbox[0]-5);x1=min(w,bbox[2]+6);y0=max(0,bbox[1]-5);y1=min(h,bbox[3]+6)
    m=mask[y0:y1,x0:x1];a=m[...,3];raw=raw[y0:y1,x0:x1];final=final[y0:y1,x0:x1];premul=m[...,:3] if mask_format=="premultiplied-on-black" else ((m[...,:3].astype(np.uint16)*a[...,None].astype(np.uint16)+127)//255).astype(np.uint8)
    maxrgb=premul.max(axis=2)
    fill=(a>=FILL_ALPHA)&(maxrgb>=160);stroke=(a>=STROKE_ALPHA)&(maxrgb<=STROKE_MAX_RGB);stroke_core=(a>=FILL_ALPHA)&(maxrgb<=STROKE_MAX_RGB);outside=a<=OUTSIDE_ALPHA
    if not fill.any():return {'status':'HOLD_NO_OPAQUE_FILL','bbox':bbox,'mask_pixels':int(len(xs)),'production_ready':False}
    bg=luminance(raw);fg=luminance(final);fillbg=ratio(fg[fill],bg[fill]);reference=np.minimum(255,premul[fill].astype(np.uint16)+(raw[fill].astype(np.uint16)*(255-a[fill,None].astype(np.uint16))+127)//255).astype(np.int16);err=np.mean(np.abs(final[fill].astype(np.int16)-reference),axis=1)
    # Exact opaque core boundary. A nearby dark stroke is necessary but not sufficient;
    # use actual decoded contrast at both fill-to-stroke and stroke-to-background links.
    boundary=fill&~binary_erosion(fill,structure=np.ones((3,3),bool),border_value=0)
    by,bx=np.nonzero(boundary);bfg=fg[by,bx];braw=bg[by,bx];bfill=ratio(bfg,braw);low=bfill<FILL_TARGET
    covered=np.zeros(len(by),bool);inner=np.zeros(len(by),float);outer=np.zeros(len(by),float);outer_same=np.zeros(len(by),float);outer_adj=np.zeros(len(by),float);actual_dark=np.zeros(len(by),bool)
    if stroke.any() and outside.any():
        odist,oidx=distance_transform_edt(~outside,return_indices=True)
        # Pair to nearest stroke sample that itself has a local unpainted neighbor.
        # Avoid crediting an internal dark pixel buried in a filled counter.
        outer_stroke=stroke&(odist<=PAIR_RADIUS)
        if outer_stroke.any():
            sdist,sidx=distance_transform_edt(~outer_stroke,return_indices=True)
            sy,sx=sidx[:,by,bx];oy,ox=oidx[:,sy,sx];covered=sdist[by,bx]<=PAIR_RADIUS
            sfg=fg[sy,sx];inner=ratio(bfg,sfg);actual_dark=sfg<bfg
            outer_same=ratio(sfg,bg[sy,sx]);outer_adj=ratio(sfg,fg[oy,ox]);outer=np.minimum(outer_same,outer_adj)
    inner_visible=covered&actual_dark&(inner>=FILL_TARGET)
    outer_visible=covered&(outer>=OUTER_TARGET)
    credible=inner_visible&outer_visible
    rescued=credible&low;lr=int(low.sum());rescue_rate=frac(credible[low])
    fill_risk=pct(fillbg,5)<FILL_TARGET;fill_error=float(np.mean(err>40))>.10
    # Explicitly no PASS/approval. A local rescue candidate only reduces one specific
    # contrast concern; fill-match/error, motion/OCR, thin edge and director remain independent.
    if fill_error:status='HOLD_FILL_IDENTITY_ERROR'
    elif not fill_risk:status='ADVISORY_FILL_OK_VISUAL_REVIEW_REQUIRED'
    elif lr and rescue_rate is not None and rescue_rate>=RESCUE_TARGET:status='ADVISORY_LOCAL_OUTLINE_RESCUE_CANDIDATE'
    else:status='HOLD_OUTLINE_VISIBILITY_UNRESOLVED'
    return {'status':status,'production_ready':False,'bbox':bbox,'mask_pixels':int(len(xs)),'fill_core_pixels':int(fill.sum()),'stroke_pixels':int(stroke.sum()),'stroke_core_pixels':int(stroke_core.sum()),'fill_boundary_pixels':int(len(by)),
        'fill_bg_p05':pct(fillbg,5),'fill_bg_low_fraction':frac(fillbg<FILL_TARGET),'fill_mae':round(float(err.mean()),6),'fill_error_over40_fraction':frac(err>40),'fill_error_advisory':bool(fill_error),
        'paired_boundary_fraction':frac(covered),'all_boundary_inner_visible_fraction':frac(inner_visible),'all_boundary_outer_visible_fraction':frac(outer_visible),'paired_fill_stroke_p05':pct(inner[covered],5),'paired_stroke_bg_same_p05':pct(outer_same[covered],5),'paired_stroke_bg_adjacent_p05':pct(outer_adj[covered],5),'paired_stroke_bg_conservative_p05':pct(outer[covered],5),
        'low_fill_boundary_pixels':lr,'low_fill_boundary_paired_fraction':frac(covered[low]),'low_fill_boundary_inner_visible_fraction':frac(inner_visible[low]),'low_fill_boundary_outer_visible_fraction':frac(outer_visible[low]),'low_fill_boundary_rescued_fraction':rescue_rate,'unresolved_low_fill_boundary_pixels':int(lr-rescued.sum()),'low_fill_boundary_credible_link_count':int(rescued.sum())}

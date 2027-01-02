"""Optional data-only caption fill/outline contrast receipt; no mask generation or edits."""
import numpy as np

MAX_PIXELS=2_100_000
MAX_MASK=250_000
MIN_MASK=24
REFERENCE_CONTRAST=4.5
# Bounded local adjacency, no optical registration or auto-alignment.
OFFSETS=sorted(((dy,dx) for dy in range(-2,3) for dx in range(-2,3)
                if dy or dx),key=lambda p:(p[0]**2+p[1]**2,p))

def _hold(reason,**more):
    return {"status":"HOLD_OUTLINE_EVIDENCE","reason":reason,**more,
            "production_ready":False,"semantic_approval":False,
            "overrides_actual_gate":False,"threshold_changed":False,"edit_performed":False}

def _shift(a,dy,dx):
    h,w=a.shape
    out=np.zeros_like(a)
    ys,ye=max(0,dy),min(h,h+dy);xs,xe=max(0,dx),min(w,w+dx)
    if ys<ye and xs<xe:
        out[ys:ye,xs:xe]=a[ys-dy:ye-dy,xs-dx:xe-dx]
    return out

def _expand(a):
    return a|_shift(a,1,0)|_shift(a,-1,0)|_shift(a,0,1)|_shift(a,0,-1)

def _perimeter(a):
    inner=a&_shift(a,1,0)&_shift(a,-1,0)&_shift(a,0,1)&_shift(a,0,-1)
    return a&~inner

def _luma(rgb):
    f=rgb.astype(np.float64)/255.
    f=np.where(f<=.04045,f/12.92,((f+.055)/1.055)**2.4)
    return .2126*f[:,0]+.7152*f[:,1]+.0722*f[:,2]

def _contrast(a,b):
    x,y=_luma(a),_luma(b)
    return (np.maximum(x,y)+.05)/(np.minimum(x,y)+.05)

def _stats(v):
    return {"samples":int(v.size),"minimum":float(v.min()),"p05":float(np.quantile(v,.05)),
            "median":float(np.median(v)),"fraction_at_reference":float((v>=REFERENCE_CONTRAST).mean())}

def _pairs(fill,stroke):
    # At most one nearest adjacent stroke sample per fill perimeter pixel,
    # deterministic offset preference; no matching across an unbounded gap.
    boundary=_perimeter(fill);remain=boundary.copy();segments=[]
    for dy,dx in OFFSETS:
        # _shift moves source by -dy,-dx, so a true location means a ring at +dy,+dx.
        take=remain&_shift(stroke,-dy,-dx)
        if take.any():
            y,x=np.nonzero(take);segments.append((y,x,y+dy,x+dx))
            remain[take]=False
    matched=int(boundary.sum())-int(remain.sum())
    return boundary,segments,matched

def inspect(clean_rgb,final_rgb,fill_mask,stroke_mask,*,verified_independent_inputs=False):
    """Analyze aligned independently authored masks; never infer a mask from RGB.

    The explicit attestation is required and cannot establish provenance itself.
    Shape/type-invalid inputs raise ValueError; inadequate evidence returns HOLD.
    """
    if verified_independent_inputs is not True:
        return _hold("independent verified mask/background provenance required")
    if any(x is None for x in (clean_rgb,final_rgb,fill_mask,stroke_mask)):
        return _hold("missing clean RGB, actual final RGB or independent mask")
    if not all(type(x) is np.ndarray for x in (clean_rgb,final_rgb,fill_mask,stroke_mask)):
        raise ValueError("exact arrays required")
    if clean_rgb.ndim!=3 or clean_rgb.shape[2]!=3 or clean_rgb.dtype!=np.uint8 or final_rgb.shape!=clean_rgb.shape or final_rgb.dtype!=np.uint8:
        raise ValueError("matching uint8 RGB arrays required")
    h,w=clean_rgb.shape[:2]
    if min(h,w)<16 or h*w>MAX_PIXELS:
        raise ValueError("bounded raster required")
    if any(m.shape!=(h,w) or m.dtype!=np.bool_ for m in (fill_mask,stroke_mask)):
        raise ValueError("matching bool masks required")
    if np.any(fill_mask&stroke_mask):
        return _hold("overlapping fill and stroke masks")
    nf,ns=int(fill_mask.sum()),int(stroke_mask.sum())
    if nf<MIN_MASK or ns<MIN_MASK:
        return _hold("outline absent or insufficient fill/stroke samples",fill_samples=nf,stroke_samples=ns)
    if max(nf,ns)>MAX_MASK:
        raise ValueError("caption mask area bound")
    outside=~(fill_mask|stroke_mask)
    oy,ox=np.nonzero(outside)
    if len(oy)<64:
        return _hold("insufficient independent background support")
    # Evenly bounded outside-mask samples; catches broad mismatch but does not
    # guarantee every outside pixel or subpixel alignment.
    if len(oy)>8192:
        i=np.linspace(0,len(oy)-1,8192,dtype=np.int64);oy=oy[i];ox=ox[i]
    err=np.abs(final_rgb[oy,ox].astype(np.int16)-clean_rgb[oy,ox].astype(np.int16)).max(axis=1)
    registration={"outside_samples":int(err.size),"outside_mean_max_channel_error":float(err.mean()),
                  "outside_p95_max_channel_error":float(np.quantile(err,.95))}
    if err.mean()>2 or np.quantile(err,.95)>8:
        return _hold("outside-mask background mismatch; registration uncertain",registration=registration)
    boundary,pairs,matched=_pairs(fill_mask,stroke_mask)
    count=int(boundary.sum())
    near=fill_mask.copy()
    for _ in range(4):
        near=_expand(near)
    support=float((stroke_mask&near).sum()/ns)
    coverage=matched/count if count else 0.
    adjacency={"fill_perimeter_pixels":count,"paired_perimeter_pixels":matched,
               "fill_perimeter_stroke_coverage":coverage,"stroke_within_4_steps_of_fill_fraction":support}
    if matched<MIN_MASK or coverage<.8 or support<.6:
        return _hold("stroke ring absent, disconnected or insufficiently matched to fill",
                     registration=registration,adjacency=adjacency)
    vals=[]
    for y,x,Y,X in pairs:
        vals.append(_contrast(final_rgb[y,x],final_rgb[Y,X]))
    fill_bg=_stats(_contrast(final_rgb[fill_mask],clean_rgb[fill_mask]))
    stroke_bg=_stats(_contrast(final_rgb[stroke_mask],clean_rgb[stroke_mask]))
    fill_stroke=_stats(np.concatenate(vals))
    details={"registration":registration,"adjacency":adjacency,
             "reference_contrast":REFERENCE_CONTRAST,"fill_vs_clean_background":fill_bg,
             "stroke_vs_clean_background":stroke_bg,"adjacent_fill_vs_stroke":fill_stroke,
             "fill_only_below_reference":fill_bg["p05"]<REFERENCE_CONTRAST}
    if stroke_bg["p05"]<REFERENCE_CONTRAST or fill_stroke["p05"]<REFERENCE_CONTRAST:
        return _hold("outline contrast weak against clean background or adjacent fill",**details)
    return {"status":"OUTLINE_CONTRAST_SUPPORT_OBSERVED_ADVISORY_ONLY",**details,
            "production_ready":False,"semantic_approval":False,"overrides_actual_gate":False,
            "threshold_changed":False,"edit_performed":False}

"""Per-glyph dark-outline edge diagnostic; strict same-call evidence only."""
import numpy as np

# Diagnostic fixtures only, not a release/readability threshold.
RATIO=4.5
CORE_ALPHA=128
RING_ALPHA=128
MAX_FILL_ON_RING=31
MIN_EDGE_COVERAGE=.80
MIN_GLYPH_CORE=12
MIN_EDGE_COUNT=8
MAX_GLYPHS=256
LUT=np.where(np.arange(256)/255<=.04045,np.arange(256)/255/12.92,
             ((np.arange(256)/255+.055)/1.055)**2.4)


def hold(reason,**kw):
    return dict(status="HOLD",reason=reason,production_ready=False,
                overrides_actual_gate=False,threshold_changed=False,
                semantic_approval=False,**kw)


def lum(rgb):
    return LUT[rgb[...,0]]*.2126+LUT[rgb[...,1]]*.7152+LUT[rgb[...,2]]*.0722


def contrast(a,b):
    return (np.maximum(a,b)+.05)/(np.minimum(a,b)+.05)


def stats(x):
    if not len(x):return None
    return dict(min=float(np.min(x)),p05=float(np.percentile(x,5)),
                median=float(np.median(x)),fraction_ge_4_5=float(np.mean(x>=RATIO)))


def inspect(clean,final,same_call_composite,fill_alpha,outline_alpha,fill_owner,outline_owner,
            *,same_call_layers_verified=False,stock_composite_verified=False,
              independent_glyph_identity_verified=False,aligned_clean_verified=False,
              native_resolution_verified=False,full_glyph_coverage_verified=False):
    if not all(x is True for x in (same_call_layers_verified,stock_composite_verified,
                independent_glyph_identity_verified,aligned_clean_verified,
                native_resolution_verified,full_glyph_coverage_verified)):
        return hold("MISSING_INDEPENDENT_SAME_CALL_PROVENANCE")
    if any(type(x) is not np.ndarray or x.dtype!=np.uint8 or x.ndim!=3 or x.shape[-1]!=3
           for x in (clean,final,same_call_composite)):
        return hold("RGB_FORMAT")
    if clean.shape!=final.shape or clean.shape!=same_call_composite.shape:
        return hold("RGB_SHAPE")
    h,w=clean.shape[:2]
    if not 16<=h<=2160 or not 16<=w<=3840 or h*w>3_000_000:
        return hold("IMAGE_BOUND")
    if not np.array_equal(final,same_call_composite):
        return hold("COMPOSITE_MISMATCH")
    # Supplied alpha planes must be actual effective simultaneous layer evidence,
    # not two independently painted/reconstructed masks or a final-dark-pixel classifier.
    if any(type(x) is not np.ndarray or x.dtype!=np.uint8 or x.shape!=(h,w)
           for x in (fill_alpha,outline_alpha)):
        return hold("ALPHA_FORMAT")
    if any(type(x) is not np.ndarray or x.dtype!=np.uint16 or x.shape!=(h,w)
           for x in (fill_owner,outline_owner)):
        return hold("OWNER_FORMAT")
    if np.any((fill_alpha>0)!=(fill_owner>0)) or np.any((outline_alpha>0)!=(outline_owner>0)):
        return hold("OWNER_ALPHA_DISAGREEMENT")
    ids=np.unique(fill_owner[fill_owner>0])
    outline_ids=np.unique(outline_owner[outline_owner>0])
    if not 1<=len(ids)<=MAX_GLYPHS or len(outline_ids)>MAX_GLYPHS:
        return hold("GLYPH_COUNT")
    if not set(map(int,outline_ids)).issubset(set(map(int,ids))):
        return hold("ORPHAN_OUTLINE")
    core=fill_alpha>=CORE_ALPHA
    exclusive=(outline_alpha>=RING_ALPHA)&(fill_alpha<=MAX_FILL_ON_RING)
    if not np.any(core):
        return hold("NO_OPAQUE_FILL")
    if np.count_nonzero(core)>100000 or np.count_nonzero(outline_alpha)>250000:
        return hold("LAYER_SUPPORT_BOUND")
    # Entire clean/final RGB equivalence outside all declared layers is a
    # conservative registration requirement. Other overlays/codec noise HOLD.
    outside=(fill_alpha==0)&(outline_alpha==0)
    if not np.any(outside) or not np.array_equal(clean[outside],final[outside]):
        return hold("CLEAN_REGISTRATION_OR_OTHER_LAYER")
    f_lum=lum(final);b_lum=lum(clean)
    raw=stats(contrast(f_lum[core],b_lum[core]))
    if not np.any(exclusive):
        return hold("NO_STRONG_EXCLUSIVE_OUTLINE",raw_fill_background=raw)
    ring_stats=stats(contrast(f_lum[exclusive],b_lum[exclusive]))
    reports=[]; weak=False
    for idv in ids:
        glyph=(fill_owner==idv)&core
        gy,gx=np.nonzero(glyph)
        if len(gy)<MIN_GLYPH_CORE:
            return hold("MISSING_OR_TINY_GLYPH_CORE",raw_fill_background=raw,
                        outline_background=ring_stats)
        # For each four-neighbor outward edge, inspect exactly next two pixels
        # along that ray. A diagonal/corner or thin stroke may HOLD deliberately.
        edge_count=supported=0; bright_fill=[]; dark_ring=[]
        for dy,dx in ((0,1),(0,-1),(1,0),(-1,0)):
            ny,nx=gy+dy,gx+dx
            valid=(ny>=0)&(ny<h)&(nx>=0)&(nx<w)
            if not np.all(valid):
                return hold("GLYPH_CLIPPED_AT_IMAGE_EDGE",raw_fill_background=raw,
                            outline_background=ring_stats)
            boundary=~glyph[ny,nx]
            y,x=gy[boundary],gx[boundary]
            edge_count+=len(y)
            for yi,xi in zip(y,x):
                y1,x1=yi+dy,xi+dx;y2,x2=yi+2*dy,xi+2*dx
                if not (0<=y2<h and 0<=x2<w):
                    continue
                if not (exclusive[y1,x1] and exclusive[y2,x2] and
                        outline_owner[y1,x1]==idv and outline_owner[y2,x2]==idv):
                    continue
                # A dark-looking background is not stroke: require actual
                # alpha evidence and visible ring contrast at BOTH pixels.
                a=f_lum[yi,xi]; candidates=[(y1,x1),(y2,x2)]
                f_to_ring=[float(contrast(a,f_lum[yr,xr])) for yr,xr in candidates]
                r_to_bg=[float(contrast(f_lum[yr,xr],b_lum[yr,xr])) for yr,xr in candidates]
                bright_fill.extend(f_to_ring);dark_ring.extend(r_to_bg)
                if (all(a>f_lum[yr,xr] for yr,xr in candidates) and
                    min(f_to_ring)>=RATIO and min(r_to_bg)>=RATIO):
                    supported+=1
        if edge_count<MIN_EDGE_COUNT:
            return hold("INSUFFICIENT_GLYPH_EDGES",raw_fill_background=raw,
                        outline_background=ring_stats)
        coverage=supported/edge_count
        weak|=coverage<MIN_EDGE_COVERAGE
        reports.append(dict(glyph_id=int(idv),fill_core_pixels=len(gy),
                        outward_edges=edge_count,supported_two_pixel_dark_edges=supported,
                        supported_edge_fraction=coverage,fill_outline_contrast=stats(np.array(bright_fill)),
                        outline_background_contrast_at_edges=stats(np.array(dark_ring))))
    result=dict(raw_fill_background=raw,outline_background=ring_stats,
                glyphs=reports,min_glyph_supported_edge_fraction=min(g["supported_edge_fraction"] for g in reports))
    if weak:return hold("WEAK_OR_THIN_DARK_OUTLINE_PER_GLYPH",**result)
    return dict(status="DARK_OUTLINE_EDGE_SUPPORT_ADVISORY_ONLY",production_ready=False,
                overrides_actual_gate=False,threshold_changed=False,semantic_approval=False,**result)

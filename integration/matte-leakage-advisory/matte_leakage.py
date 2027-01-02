"""Bounded diagnostic of already decoded RGB, clean plate and alpha; no edits."""
import numpy as np


def _mask(value, shape, name):
    if not isinstance(value, np.ndarray) or value.shape != shape or value.dtype != np.bool_:
        raise ValueError(name)
    return value


def _neighbor(a, dy, dx, fill=False):
    result = np.full_like(a, fill)
    h,w = a.shape[:2]
    ys,ye=max(0,dy),min(h,h+dy); xs,xe=max(0,dx),min(w,w+dx)
    result[ys:ye,xs:xe]=a[ys-dy:ye-dy,xs-dx:xe-dx]
    return result


def _expand(a):
    return a | _neighbor(a,1,0) | _neighbor(a,-1,0) | _neighbor(a,0,1) | _neighbor(a,0,-1)


def _align(rgb, plate, controls):
    # Fixed two-pixel search, evaluated on independent controls; no resampling.
    h,w=rgb.shape[:2]; scores=[]
    coords=[]
    for mask in controls:
        yy,xx=np.nonzero(mask)
        if len(yy)>4096:
            sel=np.linspace(0,len(yy)-1,4096,dtype=int); yy,xx=yy[sel],xx[sel]
        coords.append((yy,xx))
    for dy in range(-2,3):
        for dx in range(-2,3):
            values=[]; tails=[]
            for yy,xx in coords:
                keep=(yy-dy>=0)&(yy-dy<h)&(xx-dx>=0)&(xx-dx<w)
                if keep.sum()<.99*len(yy): break
                y,x=yy[keep],xx[keep]
                d=np.abs(rgb[y,x].astype(np.int16)-plate[y-dy,x-dx]).max(axis=1)
                values.append(float(np.median(d))); tails.append(float(np.quantile(d,.9)))
            if len(values)==len(controls): scores.append((max(values),sum(values),dy,dx,values,tails))
    scores.sort(); best=scores[0] if scores else None
    if best is None: return None,'no full-support registration'
    if best[0]>8 or max(best[5])>20: return None,'control color mismatch'
    if len(scores)>1 and scores[1][1]-best[1]<2: return None,'registration ambiguous'
    return best,None


def inspect(rgb,plate,alpha,controls,hole,known_object):
    """Controls, hole and known-object are independent declared semantic masks.

    RGB is straight, not premultiplied. Plate must depict the same scene.
    A trusted caller verifies source identity and selects masks before analysis.
    """
    if not all(isinstance(x,np.ndarray) and x.dtype==np.uint8 for x in (rgb,plate,alpha)):
        raise ValueError('uint8 arrays required')
    if rgb.ndim!=3 or rgb.shape[2]!=3 or rgb.shape!=plate.shape or alpha.shape!=rgb.shape[:2]:
        raise ValueError('shape')
    h,w=alpha.shape
    if min(h,w)<16 or h*w>2_000_000: raise ValueError('bounded dimensions')
    if not isinstance(controls,(list,tuple)) or not 2<=len(controls)<=4: raise ValueError('2–4 controls')
    controls=[_mask(x,alpha.shape,'control') for x in controls]
    hole=_mask(hole,alpha.shape,'hole'); known=_mask(known_object,alpha.shape,'known object')
    union=hole|known
    if np.any(hole&known) or not hole.any() or known.sum()<16: raise ValueError('semantic mask overlap/empty')
    for c in controls:
        if c.sum()<64 or np.any(c&union) or np.any(alpha[c]>8): raise ValueError('invalid declared background control')
        union|=c
    base={'production_ready':False,'semantic_approval':False,'overrides_actual_gate':False,'edit_performed':False}
    best,reason=_align(rgb,plate,controls)
    if reason: return {**base,'status':'AMBIGUOUS','reason':reason}
    _,_,dy,dx,errors,tails=best
    valid=_neighbor(np.ones_like(alpha,dtype=bool),dy,dx)
    aligned=_neighbor(plate,dy,dx,0)
    if np.any((hole|known)&~valid): return {**base,'status':'AMBIGUOUS','reason':'semantic masks outside registration overlap'}
    distance=np.abs(rgb.astype(np.int16)-aligned).max(axis=2)
    near=valid & (distance<=max(4,min(12,2+int(np.ceil(max(errors))))))
    visible=alpha>=32; solid=alpha>=224
    # Alpha boundary is different from an internal independently declared hole.
    boundary=visible & _expand(~solid) & valid
    # Potential near-plate RGB inside known solid object is not a leak finding.
    hole_leak=hole & visible & near
    hole_opacity=hole&visible
    object_loss=known & (alpha<224)
    edge_match=boundary&near&~hole&~known
    # Diagnostic dark/pale perimeter relative to adjacent known solid object.
    # Require neighbor support; never suggest deleting shaded object pixels.
    luminance=rgb.astype(np.int16).sum(axis=2)//3
    summed=np.zeros(alpha.shape,dtype=np.int32); count=np.zeros_like(alpha,dtype=np.uint8)
    anchors=known&solid
    for a,b in ((1,0),(-1,0),(0,1),(0,-1)):
        m=_neighbor(anchors,a,b); summed+=_neighbor(luminance,a,b,0)*m; count+=m
    delta=luminance-summed/np.maximum(count,1)
    supported_edge=boundary&~known&~hole&(count>0)
    dark=supported_edge&(delta<-24); pale=supported_edge&(delta>24)
    statuses=[]
    if hole_leak.sum()>=max(4,.02*hole.sum()): statuses.append('plate-like RGB retained in declared hole')
    if object_loss.sum()>=max(4,.02*known.sum()): statuses.append('declared object alpha loss')
    if not statuses and (hole_opacity.any() or edge_match.any() or dark.any() or pale.any()):
        statuses.append('unresolved hole or edge color; visual review required')
        status='AMBIGUOUS'
    else: status='FAIL_ADVISORY' if statuses else 'PASS_ADVISORY'
    return {**base,'status':status,'reasons':statuses,'registration_shift_xy':[dx,dy],
            'control_median_max_channel_errors':errors,'control_p90_max_channel_errors':tails,'declared_hole_pixels':int(hole.sum()),
            'visible_hole_pixels':int(hole_opacity.sum()),'plate_like_visible_hole_pixels':int(hole_leak.sum()),
            'known_object_pixels':int(known.sum()),'known_object_alpha_loss_pixels':int(object_loss.sum()),
            'known_object_plate_like_pixels':int((known&solid&near).sum()),
            'boundary_plate_like_pixels':int(edge_match.sum()),'boundary_dark_pixels':int(dark.sum()),
            'boundary_pale_pixels':int(pale.sum()),'boundary_anchor_supported_pixels':int(supported_edge.sum())}

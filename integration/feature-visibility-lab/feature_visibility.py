"""Optional director-declared feature visibility diagnostic; never semantic/production approval.
No renderer, file I/O, model, OCR, tracking, network or automatic ROI inference.
"""
import math
import numpy as np

MIN_WIDTH=3.0  # target decoded preview pixels, advisory synthetic threshold
MIN_DELTA=12.0 # weighted SDR luma code values (0..255), not WCAG/clinical rule
TARGETS=(270,180)

def _seq(x,n):
    if type(x) not in (tuple,list) or len(x)!=n:raise ValueError('bounded sequence required')
    return x

def _numbers(x,n):
    q=_seq(x,n)
    if any(type(v) not in (int,float) or not math.isfinite(v) for v in q):raise ValueError('finite numeric coordinates required')
    return np.asarray(q,dtype=np.float64)

def _bilinear(a,xy):
    # Coordinates measured from upper-left image edges; pixel centers at .5.
    x,y=xy[:,0]-.5,xy[:,1]-.5
    x0=np.floor(x).astype(int);y0=np.floor(y).astype(int)
    if np.any(x0<0) or np.any(y0<0) or np.any(x0+1>=a.shape[1]) or np.any(y0+1>=a.shape[0]):raise ValueError('sample outside preview')
    fx=x-x0;fy=y-y0
    return (a[y0,x0]*(1-fx)*(1-fy)+a[y0,x0+1]*fx*(1-fy)+a[y0+1,x0]*(1-fx)*fy+a[y0+1,x0+1]*fx*fy)

def diagnose(frame,roi,segment=None,*,target_width=270,min_width_px=MIN_WIDTH,min_delta=MIN_DELTA,edge_mode='both',reference_roi=None,max_reference_delta=25.0):
    """Measure a known feature cross-section, not its meaning, in a trusted decoded frame.
    roi=(x0,y0,x1,y1), segment=((xA,yA),(xB,yB)), all source pixel-edge coordinates.
    Edge modes both/one are declared in advance. 'one' cannot establish a two-boundary gap.
    """
    if roi is None or segment is None:return {'status':'NOT_APPLICABLE_NO_DECLARED_PROBE','production_ready':False,'semantic_approval':False}
    if type(frame) is not np.ndarray or frame.dtype!=np.uint8 or frame.ndim!=3 or frame.shape[2]!=3:raise ValueError('exact RGB uint8 ndarray required')
    h,w=frame.shape[:2]
    if (w,h) not in ((540,960),(1080,1920),(270,480),(180,320)):raise ValueError('supported 9:16 decoded frame dimensions')
    if type(target_width) is not int or target_width not in TARGETS or w%target_width:raise ValueError('integer area downsample target required')
    if type(edge_mode) is not str or edge_mode not in ('both','one'):raise ValueError('edge mode')
    if type(min_width_px) not in (int,float) or not math.isfinite(min_width_px) or not 1<=min_width_px<=20:raise ValueError('width threshold')
    if type(min_delta) not in (int,float) or not math.isfinite(min_delta) or not 1<=min_delta<=80:raise ValueError('contrast threshold')
    if type(max_reference_delta) not in (int,float) or not math.isfinite(max_reference_delta) or not 1<=max_reference_delta<=100:raise ValueError('reference threshold')
    r=_numbers(roi,4)
    if any(int(v)!=v for v in r) or not 0<=r[0]<r[2]<=w or not 0<=r[1]<r[3]<=h:raise ValueError('invalid evidence ROI')
    seg=_seq(segment,2);a,b=(_numbers(p,2) for p in seg)
    if not all(r[0]<=p[0]<r[2] and r[1]<=p[1]<r[3] for p in (a,b)):raise ValueError('segment outside declared ROI')
    factor=w//target_width;A=a/factor;B=b/factor
    length=float(np.linalg.norm(B-A))
    if length<=1e-8:raise ValueError('degenerate segment')
    u=(B-A)/length;v=np.array([-u[1],u[0]])
    ref=None
    if reference_roi is not None:
        ref=_numbers(reference_roi,4)
        if any(int(v)!=v for v in ref) or not 0<=ref[0]<ref[2]<=w or not 0<=ref[1]<ref[3]<=h:raise ValueError('invalid reference ROI')
        if min(ref[2],r[2])>max(ref[0],r[0]) and min(ref[3],r[3])>max(ref[1],r[1]):raise ValueError('reference ROI must not overlap evidence ROI')
    # Exact integer box decimation; no new raster capture. Use luma code values.
    L=(frame[...,0].astype(np.float64)*.2126+frame[...,1]*.7152+frame[...,2]*.0722)
    H=h//factor;W=w//factor
    preview=L.reshape(H,factor,W,factor).mean((1,3))
    offsets=np.array([-1.,0.,1.])
    def band(along):
        return np.array([A+t*u+s*v for t in along for s in offsets])
    inner=band(length*np.array([.2,.35,.5,.65,.8]))
    before=band(-np.array([1.,1.8,2.6]))
    after=band(length+np.array([1.,1.8,2.6]))
    samples=np.concatenate([inner,before,after])
    # Require full bilinear sampling neighborhood inside director's own ROI.
    rr=r/factor
    if np.any(samples[:,0]<rr[0]+1) or np.any(samples[:,0]>rr[2]-1) or np.any(samples[:,1]<rr[1]+1) or np.any(samples[:,1]>rr[3]-1):
        return {'status':'HOLD_INSUFFICIENT_PROBE_CONTEXT','target_width':target_width,'feature_width_px':round(length,6),'production_ready':False,'semantic_approval':False}
    x,y,z=(_bilinear(preview,p) for p in (inner,before,after))
    c=float(np.median(x));a0=float(np.median(y));b0=float(np.median(z))
    d0=abs(c-a0);d1=abs(c-b0);both=min(d0,d1);one=max(d0,d1)
    reasons=[];reference=None
    if ref is not None:
        x0,y0=int(math.ceil(ref[0]/factor)),int(math.ceil(ref[1]/factor));x1,y1=int(math.floor(ref[2]/factor)),int(math.floor(ref[3]/factor))
        if x1-x0<4 or y1-y0<4:
            return {'status':'HOLD_INSUFFICIENT_REFERENCE_CONTEXT','target_width':target_width,'feature_width_px':round(length,6),'production_ready':False,'semantic_approval':False}
        vals=preview[y0:y1,x0:x1];ref_med=float(np.median(vals));ref_delta=abs(c-ref_med)
        reference={'roi':ref.astype(int).tolist(),'luma_median':round(ref_med,6),'luma_p90_minus_p10':round(float(np.percentile(vals,90)-np.percentile(vals,10)),6),'inner_reference_delta':round(ref_delta,6),'max_reference_delta':max_reference_delta,'reference_pixel_count':int(vals.size),'reference_mismatch_advisory':bool(ref_delta>max_reference_delta)}
    if length<min_width_px:reasons.append('feature_below_preview_width_advisory')
    if (both if edge_mode=='both' else one)<min_delta:reasons.append('weak_declared_edge_contrast_advisory')
    return {'status':'HOLD_FEATURE_VISIBILITY_ADVISORY' if reasons else 'ADVISORY_FEATURE_EVIDENCE_PRESENT','production_ready':False,'semantic_approval':False,'target_width':target_width,'target_height':H,'edge_mode':edge_mode,'roi':r.astype(int).tolist(),'feature_width_px':round(length,6),'min_width_px':min_width_px,'min_delta':min_delta,'inner_luma_median':round(c,6),'before_luma_median':round(a0,6),'after_luma_median':round(b0,6),'delta_before':round(d0,6),'delta_after':round(d1,6),'both_edges_min_delta':round(both,6),'either_edge_max_delta':round(one,6),'inner_luma_p90_minus_p10':round(float(np.percentile(x,90)-np.percentile(x,10)),6),'reference':reference,'reasons':reasons}

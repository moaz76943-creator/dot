"""Optional sampled spatial-change coverage and crop feasibility advisory; no I/O or gate override."""
from __future__ import annotations
from collections import Counter,deque
import math
import numpy as np

GRID_X,GRID_Y=9,16
LAG=3
MAX_ELEMENTS=32_000_000
MAX_SAMPLES=60
BASE_CHANGE=8
TILE_SUPPORT=.02

def _int(x,a,b):
    if type(x) is not int or not a<=x<=b:raise ValueError('bounded integer required')
    return x

def _rect(v,w,h,optional=False):
    if v is None and optional:return None
    if type(v) not in (list,tuple) or len(v)!=4:raise ValueError('rectangle required')
    x0,y0,x1,y1=(_int(x,0,max(w,h)) for x in v)
    if not 0<=x0<x1<=w or not 0<=y0<y1<=h or x1-x0<2 or y1-y0<2 or (x1-x0)*(y1-y0)<64:raise ValueError('invalid or insufficient ROI')
    return x0,y0,x1,y1

def _crop(a,r):
    x,y,X,Y=r;return a[y:Y,x:X]

def _overlap(a,b):
    return min(a[2],b[2])>max(a[0],b[0]) and min(a[3],b[3])>max(a[1],b[1])

def _tiles(mask):
    h,w=mask.shape;return mask.reshape(GRID_Y,h//GRID_Y,GRID_X,w//GRID_X).mean((1,3))>=TILE_SUPPORT

def _largest(tiles):
    seen=set();best=[]
    for j,i in zip(*np.where(tiles)):
        cell=(int(j),int(i))
        if cell in seen:continue
        seen.add(cell);q=deque([cell]);comp=[]
        while q:
            y,x=q.popleft();comp.append((y,x))
            for Y,X in ((y-1,x),(y+1,x),(y,x-1),(y,x+1)):
                if 0<=Y<GRID_Y and 0<=X<GRID_X and tiles[Y,X] and (Y,X) not in seen:
                    seen.add((Y,X));q.append((Y,X))
        if len(comp)>len(best):best=comp
    bbox=None
    if best:bbox=[min(x for y,x in best),min(y for y,x in best),max(x for y,x in best)+1,max(y for y,x in best)+1]
    return len(best),bbox

def _phase(a,b,start,end):
    out=[]
    if a<start+15:out.append('early')
    if abs((a+b)/2-(start+end-1)/2)<=max(3,(end-start)/6):out.append('middle')
    if end-b<=15:out.append('end')
    return out

def _estimate_crop(masks,subject,context,w,h,min_width):
    """Geometry feasibility only from measured change support and declared required view."""
    if context is None:return {'status':'UNKNOWN_REQUIRED_CONTEXT_NOT_DECLARED'}
    if len(masks)<2:return {'status':'UNKNOWN_INSUFFICIENT_STABLE_LOCAL_PAIRS'}
    # Local subject masks only, supported in at least 2 pairs and 20% of pairs.
    support=[];subject_masks=[]
    for m in masks:
        q=np.zeros_like(m);x,y,X,Y=subject;q[y:Y,x:X]=m[y:Y,x:X];support.append(_tiles(q));subject_masks.append(q)
    tile_counts=np.sum(support,axis=0);consistent=tile_counts>=max(2,math.ceil(.20*len(masks)))
    yy,xx=np.where(consistent)
    if not len(xx):return {'status':'UNKNOWN_NO_REPEATABLE_LOCAL_TILE_SUPPORT'}
    tw,th=w//GRID_X,h//GRID_Y
    mb=(int(xx.min())*tw,int(yy.min())*th,(int(xx.max())+1)*tw,(int(yy.max())+1)*th)
    margin_x=math.ceil(.02*w);margin_y=math.ceil(.02*h)
    x=max(0,min(subject[0],context[0],mb[0])-margin_x);X=min(w,max(subject[2],context[2],mb[2])+margin_x)
    y=max(0,min(subject[1],context[1],mb[1])-margin_y);Y=min(h,max(subject[3],context[3],mb[3])+margin_y)
    k=math.ceil(max((X-x)/9,(Y-y)/16,min_width/9))
    if 9*k>=w:return {'status':'NO_TIGHTER_9_16_CROP_WHILE_PRESERVING_DECLARED_CONTEXT','required_bbox':[x,y,X,Y]}
    cw,ch=9*k,16*k
    cx=min(max(0,(x+X-cw)//2),w-cw);cy=min(max(0,(y+Y-ch)//2),h-ch)
    if not cx<=x<X<=cx+cw or not cy<=y<Y<=cy+ch:raise ValueError('crop arithmetic')
    r=(cx,cy,cx+cw,cy+ch)
    old=float(np.median([m.mean() for m in masks]));new=float(np.median([_crop(m,r).mean() for m in masks]))
    return {'status':'GEOMETRIC_CROP_CANDIDATE_ONLY','crop':list(r),'required_bbox':[x,y,X,Y],'repeatable_tile_bbox':list(mb),
            'crop_width_px':cw,'crop_height_px':ch,'scale_to_original_view_width':w/cw,
            'median_changed_fraction_full':old,'median_changed_fraction_crop':new,
            'median_subject_only_changed_fraction_full':float(np.median([m.mean() for m in subject_masks])),
            'median_subject_only_changed_fraction_crop':float(np.median([_crop(m,r).mean() for m in subject_masks])),
            'supported_local_pairs_used':len(masks),
            'limitations':'Measured mask coverage projection on stable local-action pairs only; cannot add absent later action. No reframe, upscale, semantic or QA approval.'}

def inspect(frames,frame_indices,pairs,clip_range,*,subject_roi=None,reference_roi=None,context_roi=None,min_crop_width=None):
    """Analyze explicit pairs from a trusted sampled native 30fps clip.

    Uses changed-pixel masks and connected active *tiles*, not object tracking.
    Early/middle/end coverage is advisory; no claim about unobserved intervals.
    """
    if type(frames) is not np.ndarray or frames.dtype!=np.uint8 or frames.ndim!=3:raise ValueError('exact uint8 grayscale array required')
    n,h,w=frames.shape
    if not 2<=n<=MAX_SAMPLES or frames.size>MAX_ELEMENTS or (w,h) not in ((90,160),(180,320),(270,480),(540,960)):raise ValueError('bounded supported 9:16 samples')
    if type(clip_range) not in (list,tuple) or len(clip_range)!=2:raise ValueError('clip range required')
    start,end=(_int(x,0,18000) for x in clip_range)
    if not 4<=end-start<=1200:raise ValueError('clip span bounds')
    if type(frame_indices) not in (list,tuple) or len(frame_indices)!=n:raise ValueError('frame indices required')
    ids=[_int(x,start,end-1) for x in frame_indices]
    if any(a>=b for a,b in zip(ids,ids[1:])):raise ValueError('strict increasing sampled native indices required')
    index={v:i for i,v in enumerate(ids)}
    if type(pairs) is not list or not 1<=len(pairs)<=30:raise ValueError('bounded explicit sample pairs')
    subject=_rect(subject_roi,w,h,True);reference=_rect(reference_roi,w,h,True);context=_rect(context_roi,w,h,True)
    if subject is not None and reference is not None and _overlap(subject,reference):raise ValueError('subject and reference must not overlap')
    if min_crop_width is None:min_crop_width=math.ceil(w/2)
    _int(min_crop_width,9,w)
    seen=set();rows=[];masks=[];phase_count=Counter();active_phase_count=Counter()
    for q in pairs:
        if type(q) not in (list,tuple) or len(q)!=2:raise ValueError('pair required')
        a,b=(_int(x,start,end-1) for x in q)
        if a not in index or b not in index or b-a!=LAG or (a,b) in seen:raise ValueError('exact available native lag pairs required')
        seen.add((a,b));phases=_phase(a,b,start,end)
        phase_count.update(phases)
        d=np.abs(frames[index[b]].astype(np.int16)-frames[index[a]].astype(np.int16))
        reference_mad=reference_support=reference_texture=None;stable=None;textured=None;threshold=BASE_CHANGE
        if reference is not None:
            ref=_crop(d,reference);reference_mad=float(ref.mean());reference_support=float((ref>=BASE_CHANGE).mean())
            base=_crop(frames[index[a]],reference).astype(np.int16)
            q10,q90=np.percentile(base,[10,90])
            edge=(float(np.abs(np.diff(base,axis=0)).mean())+float(np.abs(np.diff(base,axis=1)).mean()))*.5
            reference_texture={'p90_minus_p10':float(q90-q10),'mean_neighbor_delta':edge}
            textured=q90-q10>=12 and edge>=1.0
            stable=reference_mad<=1.5 and reference_support<=.02
            if stable:threshold=max(BASE_CHANGE,min(32,math.ceil(float(np.percentile(ref,90)))+3))
        mask=d>=threshold;tile=_tiles(mask);largest,bbox=_largest(tile)
        coverage=float(mask.mean());occupancy=float(tile.mean());comp=largest/(GRID_X*GRID_Y)
        smad=ssupport=None
        if subject is not None:
            dd=_crop(d,subject);smad=float(dd.mean());ssupport=float((dd>=threshold).mean())
        local=subject is not None and ((smad>=1 and ssupport>=.01) or ssupport>=.035)
        if subject is None:status='UNKNOWN_SUBJECT_NOT_DECLARED'
        elif reference is None:status='UNKNOWN_REFERENCE_NOT_DECLARED'
        elif not stable:
            status='POSSIBLE_WHOLE_FRAME_CAMERA_OR_LIGHT_CHANGE' if coverage>=.08 and occupancy>=.45 else 'UNKNOWN_REFERENCE_CHANGED'
        elif not textured:status='UNKNOWN_WEAK_REFERENCE_TEXTURE'
        elif not local:status='NO_SUPPORTED_LOCAL_ACTION_IN_PAIR'
        elif coverage<.02 or comp<.035:status='LOCAL_ACTION_SMALL_SPATIAL_EXTENT'
        elif coverage>=.035 and comp>=.04:status='BROAD_SUBJECT_CHANGE_IN_PAIR'
        else:status='LOCAL_ACTION_MODERATE_SPATIAL_EXTENT'
        if stable and textured and local:masks.append(mask);active_phase_count.update(phases)
        rows.append({'frames':[a,b],'phases':phases,'status':status,'mask_threshold':threshold,
                     'whole_frame_mad':float(d.mean()),'whole_changed_fraction':coverage,'active_tile_fraction':occupancy,
                     'largest_connected_active_tiles':largest,'largest_component_tile_fraction':comp,'largest_component_tile_bbox':bbox,
                     'subject_mad':smad,'subject_changed_fraction':ssupport,'reference_mad':reference_mad,'reference_changed_fraction':reference_support,'reference_stable':stable,'reference_texture':reference_texture,'reference_textured':bool(textured) if textured is not None else None})
    complete=all(phase_count[k]>=1 for k in ('early','middle','end'))
    crop={'status':'UNKNOWN_SUBJECT_OR_REFERENCE_NOT_DECLARED'} if subject is None or reference is None else _estimate_crop(masks,subject,context,w,h,min_crop_width)
    # A proposed crop on incomplete representative coverage is not supported.
    if not complete:crop={'status':'UNKNOWN_INCOMPLETE_REPRESENTATIVE_COVERAGE'}
    return {'status':'ADVISORY_SPATIAL_CHANGE_ONLY','representative_coverage_complete':complete,'phase_pair_counts':dict(phase_count),
            'supported_local_pairs_by_phase':{k:active_phase_count[k] for k in ('early','middle','end')},
            'pair_status_counts':dict(Counter(r['status'] for r in rows)),'rows':rows,'crop_advisory':crop,
            'production_ready':False,'overrides_actual_gate':False,'semantic_approval':False}

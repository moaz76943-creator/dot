"""Bounded NumPy-only sampled local-track advisory, never a semantic gate."""
import numpy as np
from itertools import combinations

PATCH = 4
MAX_TRACKS = 24
MIN_TRACKS = 6
MAX_SAMPLES = 256
# Synthetic diagnostic values, NOT calibrated production thresholds.
MIN_NCC = .76
UNIQUE_GAP = .035
MIN_TEXTURE = 11.
MIN_TRACK_FRACTION = .60
MIN_MOVING_SHARE = .35
MIN_ACTIVE_SHARE = .60
MAX_INACTIVE_GAP_MS = 350


def hold(reason, **extra):
    return dict(status="HOLD", reason=reason, production_approval=False, **extra)


def gray(frame):
    if frame.ndim == 2:
        return frame.astype(np.float32)
    return (frame[..., 0].astype(np.float32)*.299 +
            frame[..., 1].astype(np.float32)*.587 +
            frame[..., 2].astype(np.float32)*.114)


def rect(box,w,h):
    return (type(box) is list and len(box)==4 and
            all(type(v) is int for v in box) and
            0<=box[0]<box[2]<=w and 0<=box[1]<box[3]<=h)


def overlap(a,b):
    return max(a[0],b[0])<min(a[2],b[2]) and max(a[1],b[1])<min(a[3],b[3])


def inside(point,box,captions):
    x,y=point; p=PATCH
    return (box[0]+p<=x<box[2]-p and box[1]+p<=y<box[3]-p and
            all(not overlap([x-p,y-p,x+p+1,y+p+1],c) for c in captions))


def points(img,box,captions,step):
    x0,y0,x1,y1=box
    candidates=[]
    for y in range(y0+PATCH,y1-PATCH,step):
        for x in range(x0+PATCH,x1-PATCH,step):
            if not inside((x,y),box,captions):
                continue
            a=img[y-PATCH:y+PATCH+1,x-PATCH:x+PATCH+1]
            std=float(a.std())
            # Uniform gradients are ambiguous; require variation in both axes.
            if std>=MIN_TEXTURE and np.std(np.diff(a,axis=0))>=5 and np.std(np.diff(a,axis=1))>=5:
                candidates.append((-std,x,y))
    selected=[]
    for _,x,y in sorted(candidates):
        if all((x-a)**2+(y-b)**2>=step**2 for a,b in selected):
            selected.append((x,y))
        if len(selected)==MAX_TRACKS:
            break
    return selected


def locate(a,b,point,box,captions,radius):
    x,y=point; p=PATCH
    target=a[y-p:y+p+1,x-p:x+p+1]
    target=target-target.mean(); norm=np.sqrt(np.sum(target**2))
    if norm<=1e-8:
        return None
    xlo=max(x-radius,box[0]+p); xhi=min(x+radius+1,box[2]-p)
    ylo=max(y-radius,box[1]+p); yhi=min(y+radius+1,box[3]-p)
    if xlo>=xhi or ylo>=yhi:
        return None
    windows=np.lib.stride_tricks.sliding_window_view(
        b[ylo-p:yhi+p,xlo-p:xhi+p],(2*p+1,2*p+1))
    z=windows-windows.mean(axis=(-1,-2),keepdims=True)
    den=norm*np.sqrt(np.einsum("ijab,ijab->ij",z,z))
    scores=np.full(den.shape,-np.inf)
    np.divide(np.einsum("ab,ijab->ij",target,z),den,out=scores,where=den>1e-8)
    yy,xx=np.mgrid[ylo:yhi,xlo:xhi]
    for c in captions:
        invalid=(xx-p<c[2]) & (xx+p+1>c[0]) & (yy-p<c[3]) & (yy+p+1>c[1])
        scores[invalid]=-np.inf
    row,col=np.unravel_index(np.argmax(scores),scores.shape)
    best=float(scores[row,col]); dest=(int(xx[row,col]),int(yy[row,col]))
    if best<MIN_NCC:
        return None
    scores[max(0,row-1):row+2,max(0,col-1):col+2]=-np.inf
    if best-float(scores.max())<UNIQUE_GAP:
        return None
    return dest


def track(a,b,box,captions,step,radius):
    starts=points(a,box,captions,step)
    p=[]; q=[]
    for pt in starts:
        dest=locate(a,b,pt,box,captions,radius)
        if dest is None:
            continue
        rev=locate(b,a,dest,box,captions,radius)
        if rev is not None and np.linalg.norm(np.subtract(pt,rev))<=1:
            p.append(pt); q.append(dest)
    if len(p)<MIN_TRACKS or len(p)<len(starts)*MIN_TRACK_FRACTION:
        return None
    return np.array(p,dtype=float),np.array(q,dtype=float)


def fit(p,q):
    # Deterministic least-squares similarity [a,-b,tx;b,a,ty].
    rows=[]; values=[]
    for (x,y),(u,v) in zip(p,q):
        rows.extend([[x,-y,1,0],[y,x,0,1]]); values.extend([u,v])
    params,_,rank,_=np.linalg.lstsq(rows,values,rcond=None)
    return params if rank==4 else None


def project(p,m):
    a,b,tx,ty=m
    return p@np.array([[a,b],[-b,a]]) + np.array([tx,ty])


def camera(p,q,box,tolerance):
    # Fixed, bounded pair hypotheses; no RNG or unconstrained projective warp.
    best=None
    for i,j in combinations(range(len(p)),2):
        if np.linalg.norm(p[i]-p[j])<12:
            continue
        m=fit(p[[i,j]],q[[i,j]])
        if m is None: continue
        error=np.linalg.norm(project(p,m)-q,axis=1)
        keep=error<=tolerance; count=int(keep.sum())
        key=(count,-float(error[keep].sum()))
        if best is None or key>best[0]:
            best=(key,keep)
    if best is None or best[0][0]<max(MIN_TRACKS,len(p)*.75):
        return None
    keep=best[1]
    if np.ptp(p[keep,0])<.22*(box[2]-box[0]) or np.ptp(p[keep,1])<.22*(box[3]-box[1]):
        return None
    m=fit(p[keep],q[keep])
    if m is None: return None
    residual=np.linalg.norm(project(p[keep],m)-q[keep],axis=1)
    scale=float(np.hypot(m[0],m[1]))
    if np.median(residual)>tolerance or not .85<=scale<=1.18:
        return None
    return m, float(np.median(residual)), int(keep.sum())


def assess(frames,times_ms,hero,background,captions,*,same_shot_verified=False,
           source_frames_verified=False):
    if same_shot_verified is not True or source_frames_verified is not True:
        return hold("MISSING_SOURCE_OR_SHOT_ATTESTATION")
    if type(frames) not in (tuple,list) or not 4<=len(frames)<=MAX_SAMPLES:
        return hold("FRAME_COUNT")
    if type(times_ms) is not list or len(times_ms)!=len(frames) or any(type(t) is not int for t in times_ms):
        return hold("CLOCK")
    gaps=np.diff(times_ms) if all(0<=t<=60000 for t in times_ms) else []
    if len(gaps)!=len(frames)-1 or np.any(gaps<50) or np.any(gaps>250):
        return hold("CLOCK_CADENCE")
    f0=frames[0]
    if not isinstance(f0,np.ndarray) or f0.ndim not in (2,3):
        return hold("FRAME_FORMAT")
    shape=f0.shape; h,w=shape[:2]
    if (not 64<=w<=1080 or not 64<=h<=1920 or
        (len(shape)==3 and shape[2]!=3) or
        any(not isinstance(f,np.ndarray) or f.shape!=shape or f.dtype!=np.uint8 for f in frames)):
        return hold("FRAME_FORMAT")
    if (not rect(hero,w,h) or not rect(background,w,h) or overlap(hero,background) or
        type(captions) is not list or len(captions)>8 or not all(rect(c,w,h) for c in captions)):
        return hold("ROI")
    # Sample cadence must be chosen so displacements fit this bounded search.
    radius=max(7,min(15,round(min(w,h)*.045)))
    step=max(11,min(32,round(min(w,h)*.04)))
    tolerance=max(1.4,min(w,h)*.004)
    threshold=max(2.0,min(w,h)*.014)
    diagnostics=[]; inactive=longest=active=0
    a=gray(f0)
    for i,f in enumerate(frames[1:]):
        b=gray(f)
        bg=track(a,b,background,captions,step,radius)
        hg=track(a,b,hero,captions,step,radius)
        if bg is None or hg is None:
            return hold("INSUFFICIENT_TRACKING_OR_DISCONTINUITY",interval=i,diagnostics=diagnostics)
        cam=camera(*bg,background,tolerance)
        if cam is None:
            return hold("BACKGROUND_CAMERA_UNRESOLVED",interval=i,diagnostics=diagnostics)
        m,bg_err,bg_count=cam
        p,q=hg
        residual=np.linalg.norm(project(p,m)-q,axis=1)
        local_threshold=max(threshold,3*bg_err)
        moving_share=float(np.mean(residual>=local_threshold))
        is_active=moving_share>=MIN_MOVING_SHARE
        # Global illumination alone can produce NCC tracks but not geometric residual.
        # Track residual is the sole activity measure, not frame-wide pixel changes.
        if is_active:
            active+=int(gaps[i]); inactive=0
        else:
            inactive+=int(gaps[i]); longest=max(longest,inactive)
        diagnostics.append(dict(interval=i,time_ms=[times_ms[i],times_ms[i+1]],
            background_tracks=bg_count,hero_tracks=len(p),
            camera_similarity=[float(v) for v in m],
            background_median_residual_px=bg_err,
            moving_share=moving_share,hero_median_residual_px=float(np.median(residual)),
            threshold_px=local_threshold,active=is_active))
        a=b
    share=active/(times_ms[-1]-times_ms[0])
    result=dict(active_time_share=share,longest_inactive_gap_ms=longest,
                diagnostics=diagnostics,production_approval=False,
                semantic_review_required=True)
    if share<MIN_ACTIVE_SHARE or longest>MAX_INACTIVE_GAP_MS:
        return dict(status="HOLD",reason="LOCAL_MOTION_INSUFFICIENT",**result)
    return dict(status="ADVISORY_LOCAL_TRACK_MOTION",**result)

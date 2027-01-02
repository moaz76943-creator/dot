"""Original optional recurrence/stagnation diagnostic for a flagged similarity window.
Pure bounded NumPy; no decoder, tracking, I/O, automatic gate override or release pass.
"""
from __future__ import annotations
import math
import hashlib
import numpy as np

MAX_ELEMENTS = 32_000_000
MAX_SAMPLES = 120
# Synthetic advisory constants. No universal perception or codec-noise calibration.
CHANGE_LEVEL = 8
MOTION_MAD = 2.5
MOTION_SUPPORT = .035
QUIET_MAD = 1.5
QUIET_SUPPORT = .015
ENDPOINT_MAD = 2.0
ENDPOINT_SUPPORT = .025

def _rect(roi,h,w):
    if type(roi) not in (list,tuple) or len(roi)!=4 or any(type(v) is not int for v in roi):
        raise ValueError('exact integer ROI required')
    x0,y0,x1,y1=roi
    if not (0<=x0<x1<=w and 0<=y0<y1<=h and x1-x0>=8 and y1-y0>=8 and (x1-x0)*(y1-y0)>=128):
        raise ValueError('bounded ROI with sufficient support required')
    return x0,y0,x1,y1

def _numbers(values,n):
    if type(values) not in (tuple,list) or len(values)!=n or any(type(x) not in (int,float) or not math.isfinite(x) for x in values):
        raise ValueError('finite numeric samples required')
    return [float(x) for x in values]

def _metrics(a,b):
    d=np.abs(a.astype(np.int16)-b.astype(np.int16))
    return float(d.mean()),float((d>=CHANGE_LEVEL).mean())

def _quiet(v):
    return v[0]<=QUIET_MAD and v[1]<=QUIET_SUPPORT

def _motion(v):
    return v[0]>=MOTION_MAD and v[1]>=MOTION_SUPPORT

def _signature(a):
    # For detecting exact decoded ROI identity only; distinct hashes are not motion evidence.
    return hashlib.sha256(a.tobytes()).digest()

def _texture(a):
    q10,q90=np.percentile(a,[10,90]);a=a.astype(np.int16)
    edge=(np.abs(np.diff(a,axis=0)).mean()+np.abs(np.diff(a,axis=1)).mean())*.5
    return float(q90-q10),float(edge)

def diagnose(frames,timestamps,hero_roi,reference_roi=None,*,endpoint_flagged=True,pose_values=None):
    """Evaluate a pre-flagged endpoint window of actual decoded uint8 gray samples.

    References must be director-declared fixed, textured scene background, not
    captions/subject. No registration is attempted. Moving or weak background
    means inconclusive, not camera detection. Sampled recurrence is not proof of
    periodicity, comprehension, frame-perfect continuity, or production quality.
    """
    if type(endpoint_flagged) is not bool:raise ValueError('explicit flag required')
    if not endpoint_flagged:return {'status':'NOT_APPLICABLE_UNFLAGGED','production_ready':False,'overrides_gate':False}
    if type(frames) is not np.ndarray or frames.dtype!=np.uint8 or frames.ndim!=3:
        raise ValueError('exact uint8 gray ndarray required')
    n,h,w=frames.shape
    if not(5<=n<=MAX_SAMPLES and 24<=h<=960 and 24<=w<=540 and frames.size<=MAX_ELEMENTS):
        raise ValueError('bounded sample count and dimensions required')
    times=_numbers(timestamps,n);steps=np.diff(times)
    if times[0]<0 or np.any(steps<=0) or not .4<=times[-1]-times[0]<=3.0 or np.max(steps)>.200001:
        raise ValueError('strict increasing bounded timing with adequate sampling required')
    x0,y0,x1,y1=_rect(hero_roi,h,w)
    hero=frames[:,y0:y1,x0:x1]
    base={'production_ready':False,'overrides_gate':False,'endpoint_flagged':True,'sample_count':n,'duration_s':round(times[-1]-times[0],9)}
    if reference_roi is None:return dict(base,status='INCONCLUSIVE',reasons=['no_declared_reference'])
    a0,b0,a1,b1=_rect(reference_roi,h,w)
    if min(x1,a1)>max(x0,a0) and min(y1,b1)>max(y0,b0):raise ValueError('reference overlaps hero')
    ref=frames[:,b0:b1,a0:a1]
    # Evaluate distance from first and consecutive path. Region size and code-value
    # support together reduce single-pixel noise sensitivity; no fitted classifier.
    d=[_metrics(hero[0],v) for v in hero]
    p=[_metrics(hero[i-1],hero[i]) for i in range(1,n)]
    rd=[_metrics(ref[0],v) for v in ref]
    rp=[_metrics(ref[i-1],ref[i]) for i in range(1,n)]
    hs=len({_signature(v) for v in hero});rs=len({_signature(v) for v in ref})
    contrast,texture=_texture(ref[0])
    ref_stable=all(_quiet(v) for v in rd+rp)
    ref_textured=contrast>=12 and texture>=1.5
    active_ex=[i for i in range(1,n-1) if _motion(d[i])]
    active_steps=[i+1 for i,v in enumerate(p) if _motion(v)]
    near_endpoint=d[-1][0]<=ENDPOINT_MAD and d[-1][1]<=ENDPOINT_SUPPORT
    reasons=[]
    if not ref_textured:reasons.append('weak_reference_texture')
    if not ref_stable:reasons.append('reference_changes_camera_or_light_or_scene_unknown')
    if not near_endpoint:reasons.append('local_endpoint_does_not_return')
    status='INCONCLUSIVE'
    if not reasons:
        if hs==1 and rs==1:
            status='STAGNATION_SUPPORTED_IN_DECLARED_REGIONS'
        elif len(active_ex)>=2 and len(active_steps)>=2 and active_ex[-1]-active_ex[0]>=1:
            status='RECURRENCE_SUPPORTED_INTERMEDIATE_VISUAL_CHANGE'
        else:
            reasons.append('insufficient_change_support_noise_or_slow_motion_unknown')
    # Pose is optional corroboration metadata only; same verdict with or without.
    pose=None
    if pose_values is not None:
        vals=_numbers(pose_values,n);pose={'range':max(vals)-min(vals),'absolute_endpoint_difference':abs(vals[-1]-vals[0]),'authoritative':False}
    return dict(base,status=status,reasons=reasons,distinct_hero_signatures=hs,distinct_reference_signatures=rs,
                reference_texture={'p90_minus_p10':contrast,'mean_neighbor_delta':texture,'stable':ref_stable},
                endpoint_mad=d[-1][0],endpoint_changed_fraction=d[-1][1],
                active_intermediate_indices=active_ex,active_path_step_indices=active_steps,
                hero_path_mad_sum=float(sum(x[0] for x in p)),hero_path_peak_mad=max(x[0] for x in p),
                hero_excursion_peak_mad=max(x[0] for x in d),
                samples=[{'t':t,'from_start_mad':v[0],'from_start_changed_fraction':v[1],
                          'step_mad':None if i==0 else p[i-1][0],
                          'reference_from_start_mad':rd[i][0],'reference_step_mad':None if i==0 else rp[i-1][0]}
                         for i,(t,v) in enumerate(zip(times,d))],pose_corroboration=pose)

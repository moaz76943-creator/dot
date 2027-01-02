"""Optional pre-render sampled motion rehearsal; no decoding, I/O, or QA override."""
from __future__ import annotations
import re
import numpy as np

MAX_ELEMENTS=48_000_000
MAX_NATIVE_FRAMES=360
MAX_FRAME_ID=18000
ID=re.compile(r'[a-zA-Z][a-zA-Z0-9_-]{0,63}\Z')
LAG=3  # equal 0.1s at native 30fps
GLOBAL_QUIET=1.0
CUT_BURST=20.0
QUIET_PAIRS=3
ROI_CHANGE_LEVEL=8
ROI_MIN_MAD=1.0
ROI_MIN_SUPPORT=.015

def _int(x,a,b):
    if type(x) is not int or not a<=x<=b:raise ValueError('bounded integer required')
    return x

def _roi(r,w,h):
    if r is None:return None
    if type(r) not in (list,tuple) or len(r)!=4:raise ValueError('invalid ROI')
    x0,y0,x1,y1=(_int(x,0,max(w,h)) for x in r)
    if not 0<=x0<x1<=w or not 0<=y0<y1<=h or (x1-x0)*(y1-y0)<64:
        raise ValueError('ROI bounds or insufficient pixel support')
    return x0,y0,x1,y1

def _longest(quiet):
    run=peak=0
    for v in quiet:
        run=run+1 if v else 0
        peak=max(run,peak)
    return peak

def _tail(quiet):
    n=0
    for v in reversed(quiet):
        if not v:break
        n+=1
    return n

def _summarize(values,active):
    if not values:return {'pair_count':0,'active_ratio':None,'median_mad':None,'longest_quiet_frames':None,'quiet_tail_frames':None}
    quiet=[not x for x in active]
    return {'pair_count':len(values),'active_ratio':sum(active)/len(active),'median_mad':float(np.median(values)),
            'longest_quiet_frames':LAG*_longest(quiet),'quiet_tail_frames':LAG*_tail(quiet)}

def inspect(frames,frame_indices,shots,*,cadence):
    """Inspect trusted decoded gray samples on a declared native frame clock.

    native30: consecutive native indices; sampled10: explicit every-third frame.
    Full-native input is sampled to a common 3-frame comparison lag. Samples
    cannot prove continuity between them or unseen portions of shots.
    """
    if type(cadence) is not str or cadence not in ('native30','sampled10'):raise ValueError('declared cadence required')
    if type(frames) is not np.ndarray or frames.dtype!=np.uint8 or frames.ndim!=3:
        raise ValueError('exact uint8 grayscale ndarray required')
    n,h,w=frames.shape
    if not 2<=n<=MAX_NATIVE_FRAMES or frames.size>MAX_ELEMENTS or (w,h) not in ((54,96),(108,192),(270,480),(540,960)):
        raise ValueError('bounded supported 9:16 image shape')
    if type(frame_indices) not in (list,tuple) or len(frame_indices)!=n:raise ValueError('frame index count mismatch')
    idx=[_int(i,0,MAX_FRAME_ID-1) for i in frame_indices]
    step=1 if cadence=='native30' else LAG
    if any(b-a!=step for a,b in zip(idx,idx[1:])):raise ValueError('noncontiguous or irregular declared cadence')
    if idx[-1]-idx[0]+1>MAX_NATIVE_FRAMES:raise ValueError('rehearsal native span too long')
    if type(shots) is not list or not 1<=len(shots)<=180:raise ValueError('bounded shot list')
    plan=[];seen=set();last=None
    for s in shots:
        if type(s) is not dict or any(type(k) is not str for k in s) or not {'id','start','end'}<=set(s)<={'id','start','end','roi'}:
            raise ValueError('shot schema')
        key=s['id']
        if type(key) is not str or not ID.fullmatch(key) or key.casefold() in seen:raise ValueError('invalid or repeated shot ID')
        seen.add(key.casefold());a,b=_int(s['start'],0,MAX_FRAME_ID-1),_int(s['end'],1,MAX_FRAME_ID)
        if b<=a or (last is not None and a!=last):raise ValueError('shot gap overlap or nonpositive range')
        plan.append((key,a,b,_roi(s.get('roi'),w,h)));last=b
    if not plan[0][1]<=idx[0]<=idx[-1]<plan[-1][2]:raise ValueError('samples outside declared shots')
    phase=idx[0]%LAG
    which=[i for i,f in enumerate(idx) if f%LAG==phase]
    times=[idx[i] for i in which]
    data=frames[which]
    factor=w//54
    # Integer-area luma downsample; not FFmpeg's scaler. The production gate
    # remains authoritative; compare rehearsal metrics at same phase/scale.
    global_frames=data.reshape(len(data),96,factor,54,factor).mean((2,4))
    owner=[next(j for j,(_,a,b,_) in enumerate(plan) if a<=f<b) for f in times]
    shot_g=[[] for _ in plan];shot_r=[[] for _ in plan];shot_support=[[] for _ in plan]
    cross={}
    for i,(a,b) in enumerate(zip(times,times[1:])):
        j,k=owner[i],owner[i+1];g=float(np.mean(np.abs(global_frames[i+1]-global_frames[i])))
        if j!=k:
            if k==j+1:
                previous=shot_g[j];q=_tail([v<GLOBAL_QUIET for v in previous])
                status=('OBSERVED_QUIET_TO_BURST_RISK' if q>=QUIET_PAIRS and g>=CUT_BURST
                        else 'UNKNOWN_INSUFFICIENT_PRE_CUT_COVERAGE' if g>=CUT_BURST and len(previous)<QUIET_PAIRS
                        else 'OBSERVED_NO_RISK_IN_SAMPLES')
                cross[k]={'status':status,
                          'sample_pair':[a,b],'preceding_quiet_frames':q*LAG,'cut_mad':g}
            else:
                for boundary in range(j+1,k+1):
                    cross[boundary]={'status':'UNKNOWN_MULTIPLE_BOUNDARIES_IN_SAMPLE_PAIR','sample_pair':[a,b]}
            continue
        shot_g[j].append(g)
        r=plan[j][3]
        if r is not None:
            x0,y0,x1,y1=r
            delta=np.abs(data[i+1,y0:y1,x0:x1].astype(np.int16)-data[i,y0:y1,x0:x1].astype(np.int16))
            shot_r[j].append(float(delta.mean()));shot_support[j].append(float((delta>=ROI_CHANGE_LEVEL).mean()))
    rows=[]
    for j,(key,a,b,r) in enumerate(plan):
        sample_start=a+(phase-a)%LAG
        expected=len(range(sample_start,b,LAG));observed=sum(a<=f<b for f in times)
        complete_native=cadence=='native30' and idx[0]<=a and idx[-1]>=b-1
        coverage=('FULL_NATIVE_INPUT' if complete_native else 'COMPLETE_SAMPLED_PHASE_ONLY' if observed==expected and expected>0 else 'PARTIAL_OR_NO_SAMPLE_COVERAGE')
        gv=shot_g[j];rv=shot_r[j];rs=shot_support[j]
        global_row=_summarize(gv,[v>=GLOBAL_QUIET for v in gv])
        local_row=None if r is None else _summarize(rv,[v>=ROI_MIN_MAD and s>=ROI_MIN_SUPPORT for v,s in zip(rv,rs)])
        if local_row is not None:local_row['median_changed_fraction_ge8']=float(np.median(rs)) if rs else None
        rows.append({'shot_id':key,'start':a,'end':b,'coverage':coverage,'observed_samples':observed,'expected_phase_samples':expected,
                     'global':global_row,'declared_roi':list(r) if r else None,'local':local_row,
                     'local_status':'UNKNOWN_NO_DECLARED_ROI' if local_row is None else 'SAMPLED_LOCAL_CHANGE_DIAGNOSTIC'})
    boundaries=[{'cut_frame':plan[k][1],**cross.get(k,{'status':'UNKNOWN_BOUNDARY_NOT_OBSERVED'})} for k in range(1,len(plan))]
    return {'status':'ADVISORY_SAMPLED_MOTION_ONLY','input_cadence':cadence,'native_frame_span':[idx[0],idx[-1]+1],
            'comparison_lag_frames':LAG,'comparison_phase':phase,'comparison_samples':times,'shots':rows,'cut_diagnostics':boundaries,
            'production_ready':False,'semantic_approval':False,'overrides_actual_gate':False}

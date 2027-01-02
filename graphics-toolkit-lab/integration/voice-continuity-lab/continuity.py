"""Original bounded speech-only PCM diagnostics. No decoder, file I/O, edit or dispatch."""
from __future__ import annotations
import numpy as np
import math

RATES=(16000,24000,48000)
MAX_SECONDS=90
MAX_BOUNDARIES=128

class InputError(ValueError):pass

def need(x,m):
    if not x:raise InputError(m)

def pcm(a,sr):
    """Trusted ndarray data only; explicit mono/stereo, normalized finite PCM."""
    need(type(sr) is int and sr in RATES,"sample rate")
    need(type(a) is np.ndarray and a.dtype in (np.dtype("float32"),np.dtype("float64")),"exact float PCM array")
    need(a.ndim==2 and a.shape[1] in (1,2) and 0<a.shape[0]<=MAX_SECONDS*sr,"bounded explicit channels")
    need(a.flags.c_contiguous,"contiguous PCM")
    need(np.isfinite(a).all() and float(np.abs(a).max())<=1.0,"finite normalized sample range")
    return a

def db(rms):
    return 20*math.log10(max(float(rms),1e-12))

def segment_gain(a,sr):
    """Speech-only input. Block activity is amplitude proxy, not ASR/VAD/LUFS."""
    a=pcm(a,sr); n,channels=a.shape
    if n<6*sr:return {"status":"HOLD_INSUFFICIENT_DURATION","channels":[],"is_lufs":False}
    # Inactive quiet blocks never lower an otherwise good sentence's voiced RMS.
    # At fixed 20ms, discard only incomplete tail; a 2s window is 100 blocks.
    block=sr//50;count=n//block
    q=a[:count*block].reshape(count,block,channels)
    energy=np.mean(q*q,axis=1,dtype=np.float64)
    floors=10**(-55/10)
    rows=[]
    for c in range(channels):
        windows=[]
        for st in range(0,count-99,50):
            e=energy[st:st+100,c];active=e>floors;fraction=float(active.mean())
            level=db(math.sqrt(float(e[active].mean()))) if active.any() else None
            windows.append({"start_sample":st*block,"active_fraction":round(fraction,3),"rms_dbfs":round(level,3) if level is not None else None})
        ref=[w["rms_dbfs"]for w in windows if w["active_fraction"]>=.25 and w["rms_dbfs"] is not None and w["rms_dbfs"]>-45]
        active=[w for w in windows if w["active_fraction"]>=.15 and w["rms_dbfs"] is not None]
        if len(ref)<5 or len(active)<5:
            rows.append({"channel":c,"status":"HOLD_INSUFFICIENT_ACTIVE_REFERENCE","reference_windows":len(ref),"active_windows":len(active),"windows":windows,"events":[]})
            continue
        med=float(np.median(ref));events=[]
        for w in windows:
            w["deviation_db"]=round(w["rms_dbfs"]-med,3) if w["active_fraction"]>=.15 and w["rms_dbfs"] is not None else None
        for x,y in zip(windows,windows[1:]):
            u,v=x["deviation_db"],y["deviation_db"]
            if u is not None and v is not None and ((u<=-5 and v<=-5)or(u>=5 and v>=5)):
                events.append({"start_sample":x["start_sample"],"end_sample_exclusive":y["start_sample"]+2*sr,"deviations_db":[u,v]})
        rows.append({"channel":c,"status":"HOLD_SEGMENT_GAIN_DEVIATION" if events else "PASS_SAMPLED_GAIN_PROXY","reference_dbfs":round(med,3),"reference_windows":len(ref),"active_windows":len(active),"windows":windows,"events":events})
    return {"status":"PASS_SAMPLED_GAIN_PROXY" if all(r["status"]=="PASS_SAMPLED_GAIN_PROXY"for r in rows) else "HOLD_SEGMENT_GAIN","channels":rows,"is_lufs":False,"block_ms":20,"window_s":2,"hop_s":1,"activity_floor_dbfs":-55,"same_side_pair_threshold_db":5,"speech_only_required":True}

def robust_rms(x):
    """Winsorized RMS: guard against one nearby impulse dominating baseline."""
    if not len(x):return 0.0
    y=np.abs(x);limit=float(np.quantile(y,.95))
    return float(np.sqrt(np.mean(np.minimum(y,limit)**2,dtype=np.float64)))

def boundary_discontinuities(a,sr,boundaries):
    """Only caller-verified exact sample joins. No automatic repair or global click scan."""
    a=pcm(a,sr);n,channels=a.shape
    need(type(boundaries) is list and 0<len(boundaries)<=MAX_BOUNDARIES,"bounded nonempty exact boundary list")
    need(all(type(b) is int and 0<b<n for b in boundaries) and boundaries==sorted(set(boundaries)),"strictly increasing internal sample indices")
    context=sr//50;exclude=max(2,sr//1000);around=max(3,sr//250)
    output=[]
    for b in boundaries:
        if b<context+2 or n-b<context+2:
            output.append({"sample":b,"status":"HOLD_INSUFFICIENT_CONTEXT","channels":[]})
            continue
        channels_out=[]
        for c in range(channels):
            x=a[b-context-2:b+context+2,c].astype(np.float64,copy=False)
            if not np.any(np.abs(x)>10**(-80/20)):
                channels_out.append({"channel":c,"status":"HOLD_QUIET_CONTEXT","reason":"near-silent both sides; no meaningful audible join"});continue
            center=context+2
            d=np.diff(x);s=np.diff(d)
            j=center-1 # x[center]-x[center-1]
            dctx=np.concatenate((d[:j-exclude],d[j+exclude+1:]))
            sctx=np.concatenate((s[:j-exclude-1],s[j+exclude+1:]))
            jump=float(abs(d[j]));bend=float(max(abs(s[j-1]),abs(s[j])))
            dbase=robust_rms(dctx);sbase=robust_rms(sctx)
            jr=jump/max(dbase,1e-6);br=bend/max(sbase,1e-6)
            # A wider transient (plosive / impact) can look like a splice.
            # Preserve as review-only ambiguity instead of automatic correction.
            dd=np.abs(d[j-around:j+around+1]);other=np.delete(dd,np.arange(around-1,around+2))
            near_ratio=float(np.mean(other>=max(.02,jump*.35))) if len(other) else 0.
            dc=float(abs(np.median(x[center+exclude:])-np.median(x[:center-exclude])))
            suspect_jump=jump>=.08 and jr>=6
            suspect_bend=bend>=.02 and br>=10
            # A burst can inflate the local baseline and hide the isolated-jump
            # ratio entirely. Distinguish a localized, broad change from a
            # continuous high-frequency tone by comparing the quieter side.
            side_floor=min(robust_rms(d[:j-around]),robust_rms(d[j+around+1:]))
            transient_ratio=robust_rms(dd)/max(side_floor,1e-6)
            broad_ambiguous=(jump>=.08 or bend>=.02) and near_ratio>.08 and (suspect_jump or suspect_bend or transient_ratio>=3)
            status="HOLD_TRANSIENT_AMBIGUITY" if broad_ambiguous else ("HOLD_DISCONTINUITY" if suspect_jump or suspect_bend else "PASS_SAMPLED_BOUNDARY")
            channels_out.append({"channel":c,"status":status,"sample_jump":round(jump,7),"second_difference":round(bend,7),"jump_ratio":round(jr,3),"bend_ratio":round(br,3),"before_after_median_shift":round(dc,7),"nearby_transient_fraction":round(near_ratio,4),"transient_ratio_vs_quieter_side":round(transient_ratio,3)})
        status="PASS_SAMPLED_BOUNDARY" if all(c["status"]=="PASS_SAMPLED_BOUNDARY" for c in channels_out) else "HOLD_BOUNDARY"
        output.append({"sample":b,"status":status,"channels":channels_out})
    return {"status":"PASS_SAMPLED_BOUNDARIES" if all(r["status"]=="PASS_SAMPLED_BOUNDARY"for r in output)else "HOLD_BOUNDARIES","boundaries":output,"automatic_edits":False,"exact_sample_coordinates_required":True,"context_ms":20}

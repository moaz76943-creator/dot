"""Data-only aligned matched-state change advisory. No warping or image edits."""
import numpy as np

CHANGE_THRESHOLD=8
CONTROL_MAD_MAX=2.0
CONTROL_SUPPORT_MAX=.02
MAX_PIXELS=2_073_600
MIN_REGION=64
INTENTS=("orientation_change","position_change","part_state_change","material_appearance_change")

def _hold(reason,**details):
    return {"status":"HOLD_MATCHED_STATE_EVIDENCE","reason":reason,**details,
            "production_ready":False,"semantic_approval":False,"overrides_actual_gate":False,
            "physical_process_proven":False,"object_identity_proven":False,"edit_performed":False}

def _rect(r,w,h):
    if type(r) is not list or len(r)!=4 or any(type(x) is not int for x in r):raise ValueError("integer pixel-edge rectangle required")
    x,y,X,Y=r
    if not (0<=x<X<=w and 0<=y<Y<=h and X-x>=2 and Y-y>=2 and (X-x)*(Y-y)>=MIN_REGION):raise ValueError("empty, small or out-of-bounds ROI")
    return x,y,X,Y

def _overlap(a,b):
    return max(a[0],b[0])<min(a[2],b[2]) and max(a[1],b[1])<min(a[3],b[3])

def _read(before,after,box):
    x,y,X,Y=box
    a=before[y:Y,x:X].astype(np.int16);b=after[y:Y,x:X].astype(np.int16)
    diff=np.abs(a-b)
    changed=diff.max(axis=2)>=CHANGE_THRESHOLD
    luma=a.mean(axis=2)
    p10,p90=np.quantile(luma,[.10,.90])
    edge=(np.abs(np.diff(luma,axis=0)).mean()+np.abs(np.diff(luma,axis=1)).mean())/2
    return {"box":list(box),"pixels":int(changed.size),"absolute_channel_sum":int(diff.sum()),
            "changed_pixels":int(changed.sum()),"mad":float(diff.mean()),
            "changed_support":float(changed.mean()),"before_rgb_mean_p90_p10":float(p90-p10),
            "before_neighbor_rgb_mean_difference":float(edge)}

def _aggregate(rows,frame_pixels):
    n=sum(x["pixels"] for x in rows)
    changes=sum(x["changed_pixels"] for x in rows)
    return {"pixels":n,"frame_coverage":n/frame_pixels,
            "mad":sum(x["absolute_channel_sum"] for x in rows)/(3*n),
            "changed_pixels":changes,"changed_support":changes/n,
            "changed_coverage_of_frame":changes/frame_pixels}

def inspect(before,after,*,native_size,target_rois,control_rois,intent,
            verified_source_alignment=False,verified_independent_intent=False):
    """Compare declared aligned regions; no inference of their identity or relevance.

    Ratios are diagnostic change contrast (target change / control change), not
    color-readability contrast or a measured physical transformation.
    """
    if verified_source_alignment is not True or verified_independent_intent is not True:
        return _hold("independent aligned-source and semantic intent attestations required")
    if before is None or after is None or target_rois is None or control_rois is None:
        return _hold("missing actual aligned arrays or independently declared regions")
    if type(intent) is not str or intent not in INTENTS:
        return _hold("explicit independently declared transition intent required")
    if not all(type(x) is np.ndarray and x.dtype==np.uint8 for x in (before,after)):
        raise ValueError("exact uint8 RGB arrays required")
    if before.ndim!=3 or before.shape[2]!=3 or after.shape!=before.shape:
        raise ValueError("identical native RGB shapes required")
    h,w=before.shape[:2]
    if h*w>MAX_PIXELS or min(h,w)<16 or 16*w!=9*h:
        raise ValueError("bounded native 9:16 raster required")
    if type(native_size) is not list or len(native_size)!=2 or any(type(x) is not int for x in native_size) or native_size!=[w,h]:
        raise ValueError("declared native size differs")
    if type(target_rois) is not list or not 1<=len(target_rois)<=4 or type(control_rois) is not list or not 2<=len(control_rois)<=4:
        return _hold("bounded target and at least two independently declared control ROIs required")
    target=[_rect(r,w,h) for r in target_rois];control=[_rect(r,w,h) for r in control_rois]
    allr=target+control
    if any(_overlap(a,b) for i,a in enumerate(allr) for b in allr[i+1:]):
        return _hold("declared regions overlap; no independent control")
    tr=[_read(before,after,r) for r in target];cr=[_read(before,after,r) for r in control]
    t,c=_aggregate(tr,h*w),_aggregate(cr,h*w)
    ratio=t["mad"]/c["mad"] if c["mad"]>0 else None
    sratio=t["changed_support"]/c["changed_support"] if c["changed_support"]>0 else None
    details={"intent":intent,"native_size":[w,h],"change_threshold_max_channel":CHANGE_THRESHOLD,
             "target":t,"control":c,"target_rows":tr,"control_rows":cr,
             "target_to_control_change_mad_ratio":ratio,"target_to_control_changed_support_ratio":sratio,
             "ratio_note":"null when control denominator zero; no infinite or automatically favorable inference"}
    if any(x["before_rgb_mean_p90_p10"]<12 or x["before_neighbor_rgb_mean_difference"]<2 for x in cr):
        return _hold("weakly textured control cannot establish alignment",**details)
    if any(x["mad"]>CONTROL_MAD_MAX or x["changed_support"]>CONTROL_SUPPORT_MAX for x in cr):
        return _hold("control region changed; alignment/global lighting uncertain",**details)
    if t["changed_pixels"]==0:status="NO_TARGET_CHANGE_AT_ADVISORY_THRESHOLD"
    elif t["mad"]<2 or t["changed_support"]<.02:status="LOW_TARGET_CHANGE_EVIDENCE_ADVISORY_ONLY"
    else:status="LOCALIZED_TARGET_CHANGE_OBSERVED_ADVISORY_ONLY"
    return {"status":status,**details,
            "production_ready":False,"semantic_approval":False,"overrides_actual_gate":False,
            "physical_process_proven":False,"object_identity_proven":False,"edit_performed":False}

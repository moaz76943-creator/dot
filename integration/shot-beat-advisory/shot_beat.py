"""Original optional pre-render shot-beat metadata advisory. No semantic model or I/O."""
from __future__ import annotations
import re

MAX_FRAMES=18000
MAX_SHOTS=180
MAX_EVENTS_PER_SHOT=16
MAX_GAP=120
TOKEN=re.compile(r'[a-zA-Z][a-zA-Z0-9_-]{0,63}\Z')
PLAN_FIELDS={'fps','total_frames','shots'}
SHOT_FIELDS={'id','start_frame','end_frame_exclusive','source_id','view_kind','events'}
EVENT_FIELDS={'frame','kind','subject_id','action_id','visible_payoff_id','before_token','after_token'}
MEANING_KINDS={'state_change','comparison_reveal','new_detail_reveal'}
CAMERA_KINDS={'camera_only','crop_only','zoom_only','lighting_only','transition_only','repeated_view'}
VIEW_KINDS={'locked','new_angle','crop','zoom','pan','orbit','dolly','tracked','mixed'}
PLACEHOLDERS={'unknown','todo','none','same','change','different','new','better','tbd','placeholder','reveal','result','motion'}

class TimelineError(ValueError):pass

def _exact(x,fields,required=None):
    if type(x) is not dict or not all(type(k) is str for k in x):raise TimelineError('invalid record')
    required=fields if required is None else required
    if not required<=set(x)<=fields:raise TimelineError('invalid record fields')

def _int(x,lo,hi):
    if type(x) is not int or not lo<=x<=hi:raise TimelineError('invalid integer clock')
    return x

def _id(x,optional=False):
    if x is None and optional:return None
    if type(x) is not str or not TOKEN.fullmatch(x):raise TimelineError('invalid opaque ID')
    return x.casefold()

def _bounded(x,lo,hi):
    if type(x) is not list or not lo<=len(x)<=hi:raise TimelineError('invalid bounded list')
    return x

def inspect(plan,*,max_gap_frames=MAX_GAP):
    """Count supported declarations only, not semantic facts or actual rendered changes.

    Time ranges half-open, absolute integer native 30fps. Event frame is the
    planned first visible evidence, not the shot start unless actually declared.
    A supported event needs a distinct subject/action/payoff and before/after
    labels; reused payoff/state pairs cannot reset the gap by renaming the shot.
    """
    _exact(plan,PLAN_FIELDS)
    _int(plan['fps'],30,30)
    total=_int(plan['total_frames'],1,MAX_FRAMES)
    limit=_int(max_gap_frames,1,MAX_GAP)
    shots=_bounded(plan['shots'],1,MAX_SHOTS)
    cursor=0;shot_ids=set();accepted=[];rows=[];unknown=[];seen=set();payoffs=set()
    for shot in shots:
        _exact(shot,SHOT_FIELDS,{'id','start_frame','end_frame_exclusive'})
        shotid=_id(shot['id'])
        if shotid in shot_ids:raise TimelineError('duplicate shot ID')
        shot_ids.add(shotid)
        start=_int(shot['start_frame'],0,total-1);end=_int(shot['end_frame_exclusive'],1,total)
        if start!=cursor or end<=start:raise TimelineError('gap, overlap or empty shot')
        cursor=end
        source=_id(shot.get('source_id'),True);view=_id(shot.get('view_kind'),True)
        eventclock=start-1
        events=_bounded(shot.get('events',[]) if shot.get('events') is not None else [],0,MAX_EVENTS_PER_SHOT)
        unknown_start=None
        if not events:
            unknown.append((start,end,shotid));rows.append({'shot_id':shotid,'frame':start,'status':'UNKNOWN_NO_EVENT_DECLARED'})
        for event in events:
            _exact(event,EVENT_FIELDS,{'frame'})
            frame=_int(event['frame'],start,end-1)
            if frame<=eventclock:raise TimelineError('event clocks must strictly increase within shot')
            eventclock=frame
            if unknown_start is not None:
                unknown.append((unknown_start,frame,shotid));unknown_start=None
            kind=_id(event.get('kind'),True)
            subject,action,payoff,before,after=(_id(event.get(k),True) for k in ('subject_id','action_id','visible_payoff_id','before_token','after_token'))
            missing=any(v is None or v in PLACEHOLDERS for v in (source,subject,action,payoff,before,after))
            if kind in CAMERA_KINDS:
                status='NO_DECLARED_NEW_INFORMATION_CAMERA_OR_REPEAT_ONLY'
            elif kind not in MEANING_KINDS or view not in VIEW_KINDS or missing:
                status='UNKNOWN_AMBIGUOUS_OR_UNSUPPORTED_DECLARATION'
            elif before==after:
                status='UNKNOWN_NO_DISTINCT_VISIBLE_STATE'
            else:
                # Across sources and views, the same subject+payoff or same
                # before/after state does not create new information automatically.
                # Distinct action is necessary metadata, not proof of reality.
                key=(subject,before,after);pkey=(subject,payoff)
                if key in seen or pkey in payoffs:
                    status='NO_DECLARED_NEW_INFORMATION_REPEAT'
                else:
                    status='SUPPORTED_DECLARATION_ONLY';accepted.append(frame);seen.add(key);payoffs.add(pkey)
            rows.append({'shot_id':shotid,'frame':frame,'status':status})
            if status.startswith('UNKNOWN'):unknown_start=frame
        if unknown_start is not None:unknown.append((unknown_start,end,shotid))
    if cursor!=total:raise TimelineError('timeline must cover total_frames exactly')
    # A planned declaration at frame 0 establishes the starting visual. No
    # later unsupported or unknown event resets the elapsed-information clock.
    anchors=[0]+[f for f in accepted if f>0]+[total]
    intervals=[]
    for a,b in zip(anchors,anchors[1:]):
        if b-a>limit:
            u=sorted({s for c,d,s in unknown if c<b and d>a})
            intervals.append({'start_frame':a,'end_frame_exclusive':b,'frames':b-a,
                              'seconds':(b-a)/30,'status':'UNKNOWN_METADATA_LONG_INTERVAL' if u else 'LONG_INTERVAL_WITHOUT_SUPPORTED_CHANGE',
                              'unknown_shot_ids':u})
    status=('ADVISORY_LONG_INTERVALS' if intervals else 'ADVISORY_METADATA_UNKNOWN' if unknown else 'ADVISORY_DECLARED_BEATS_WITHIN_BUDGET')
    return {'status':status,'fps':30,'total_frames':total,'max_gap_frames':limit,
            'supported_declaration_frames':accepted,'long_intervals':intervals,'event_diagnostics':rows,
            'unknown_shot_ids':sorted({s for _,_,s in unknown}),
            'longest_declared_interval_frames':max(b-a for a,b in zip(anchors,anchors[1:])),
            'render_authorized':False,'production_ready':False,'semantic_approval':False,'overrides_actual_gate':False}

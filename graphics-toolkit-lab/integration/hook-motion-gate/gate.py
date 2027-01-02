"""Editorial evidence coverage: conservative HOLD, never release authorization.
All frame numbers are native 30 fps; a reviewer must validate actual decoded events.
Camera pans, crops, captions, cuts and generic optical flow are not evidence of action.
"""
from __future__ import annotations
import re

FPS = 30
MAX_GAP = 90  # 3 seconds: owner-directed editorial target, not retention prediction
HOOK_START_MAX = 15
HOOK_PAYOFF_MAX = 60
KINDS = frozenset({'physical_motion', 'physical_state_change', 'causal_reveal'})
HEX = re.compile(r'^[0-9a-f]{64}$')

def evaluate(report: dict, expected_sha: str, expected_frames: int) -> dict:
    """Reject missing/stale/weak review evidence. No evidence generation or semantic inference."""
    errors = []
    if not isinstance(report, dict) or not isinstance(expected_sha, str) or not HEX.fullmatch(expected_sha):
        raise ValueError('invalid evidence identity')
    if type(expected_frames) is not int or expected_frames < 60:
        raise ValueError('requires at least two seconds at native 30 fps')
    if report.get('sha256') != expected_sha or report.get('frames') != expected_frames or report.get('fps') != FPS:
        return {'status':'HOLD', 'issues':['stale_or_wrong_artifact']}
    if report.get('complete_review') is not True:
        errors.append('complete_render_not_reviewed')
    if report.get('topic_useful') is not True or report.get('hook_understandable_without_audio') is not True:
        errors.append('topic_or_visual_hook_unverified')
    if report.get('owner_rejected') is True:
        errors.append('owner_rejected')
    raw = report.get('events')
    if not isinstance(raw, list):
        return {'status':'HOLD','issues':errors+['missing_events']}
    events=[]; ids=set()
    for event in raw:
        if not isinstance(event, dict):
            errors.append('invalid_event'); continue
        a,b=event.get('start'),event.get('end')
        evidence=event.get('evidence_sha256'); role=event.get('role')
        if (type(a) is not int or type(b) is not int or not 0 <= a < b <= expected_frames or
            not isinstance(role,str) or not role.strip() or role in ids or
            not isinstance(evidence,str) or not HEX.fullmatch(evidence) or
            not isinstance(event.get('kind'),str) or event.get('kind') not in KINDS or
            event.get('decoded_review') is not True or
            event.get('specific_visual_change') is not True):
            errors.append('invalid_or_noncausal_event'); continue
        ids.add(role); events.append(event)
    events.sort(key=lambda e: (e['start'], e['end']))
    hooks=[e for e in events if e.get('hook_payoff') is True and e['start']<=HOOK_START_MAX and e['end']<=HOOK_PAYOFF_MAX]
    if not hooks:
        errors.append('no_verified_visual_payoff_by_two_seconds')
    # Gaps measured over identified causal action intervals, not movement of camera/text.
    cursor=0; gaps=[]
    for event in events:
        if event['start']>cursor:
            gaps.append([cursor,event['start']])
        cursor=max(cursor,event['end'])
    if cursor<expected_frames: gaps.append([cursor,expected_frames])
    max_gap=max((b-a for a,b in gaps),default=0)
    if max_gap>MAX_GAP: errors.append('causal_action_gap_over_three_seconds')
    if expected_frames>=180 and len(events)<3: errors.append('insufficient_distinct_causal_events')
    return {'status':'HOLD' if errors else 'EDITORIAL_EVIDENCE_COMPLETE_ONLY',
            'issues':sorted(set(errors)),'verified_roles':[e['role'] for e in events],
            'longest_unexplained_gap_frames':max_gap,'longest_unexplained_gap_s':max_gap/FPS,
            'scope':'Declared, independently reviewed event coverage only; no automatic semantic, virality, or release approval.'}

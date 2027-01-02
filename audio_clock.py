"""Exact rational episode/frame/sample mapping and bounded PCM assembly."""
from fractions import Fraction
from clock import validate,ident

MAX_PCM=16_000_000


def _rate(v):
    if type(v) is not int or v not in (16000,22050,24000,32000,44100,48000,96000):raise ValueError('sample rate')
    return v


def _channels(v):
    if type(v) is not int or v not in (1,2):raise ValueError('channels')
    return v


def clock_plan(data):
    if type(data) is not dict or set(data)!={'schema','episode','sample_rate','channels'} or data['schema']!='long-audio-clock-v1':raise ValueError('audio profile')
    p=validate(data['episode']);rate=Fraction(p['fps']['num'],p['fps']['den']);sr=_rate(data['sample_rate']);ch=_channels(data['channels'])
    def boundary(f):
        exact=Fraction(f*sr,1)/rate;offset=exact.numerator//exact.denominator;residual=exact-offset
        return {'frame':f,'sample':offset,'exact_sample':{'num':exact.numerator,'den':exact.denominator},'fractional_residual':{'num':residual.numerator,'den':residual.denominator}}
    total=boundary(p['frames']);rows=[];prev=0
    for chapter in p['chapters']:
        a=boundary(chapter['start_frame']);b=boundary(chapter['end_frame'])
        if a['sample']!=prev or b['sample']<=a['sample']:raise ValueError('chapter sample gap/overlap or zero length')
        rows.append({'id':chapter['id'],'start':a,'end':b,'sample_count':b['sample']-a['sample']});prev=b['sample']
    if prev!=total['sample']:raise ValueError('terminal sample mismatch')
    return {'schema':'audio-clock-plan-v1','episode_id':p['episode_id'],'sample_rate':sr,'channels':ch,'sample_format':'s16le','bytes_per_sample_frame':2*ch,'frames':p['frames'],'fps':p['fps'],'total_samples':total['sample'],'terminal_boundary':total,'rounding':'absolute rational floor at each boundary; residual <1 sample, no accumulated rounding','chapters':rows,'actual_pcm_verified':False,'production_ready':False}


def _segments(plan):
    sr=_rate(plan['sample_rate']);ch=_channels(plan['channels']);step=2*ch
    if plan['bytes_per_sample_frame']!=step or type(plan['total_samples']) is not int or not 1<=plan['total_samples']*step<=MAX_PCM:raise ValueError('bounded PCM fixture')
    at=0;out=[];seen=set()
    for r in plan['chapters']:
        id=ident(r['id']);a,b=r['start']['sample'],r['end']['sample']
        if id in seen or type(a) is not int or type(b) is not int or a!=at or not a<b<=plan['total_samples'] or r['sample_count']!=b-a:raise ValueError('PCM chapter gap/overlap/identity')
        seen.add(id);out.append((id,a,b));at=b
    if at!=plan['total_samples']:raise ValueError('PCM terminal')
    return out,step


def split_pcm(pcm,plan):
    """Return read-only chapter views, only on explicit in-memory PCM bytes."""
    if type(pcm) is not bytes:raise ValueError('immutable PCM bytes required')
    segments,step=_segments(plan)
    if len(pcm)!=plan['total_samples']*step:raise ValueError('PCM length')
    m=memoryview(pcm);return [(id,m[a*step:b*step]) for id,a,b in segments]


def assemble_pcm(chunks,plan):
    """Yield exact validated contiguous chunks in order; no WAV file or edits."""
    segments,step=_segments(plan)
    if type(chunks) is not list or len(chunks)!=len(segments):raise ValueError('chapter chunk count')
    for pair,(id,a,b) in zip(chunks,segments):
        if type(pair) is not tuple or len(pair)!=2 or pair[0]!=id or not isinstance(pair[1],memoryview) or not pair[1].readonly or pair[1].format!='B' or pair[1].nbytes!=(b-a)*step:raise ValueError('chapter chunk mismatch')
    for _,chunk in chunks:yield chunk


def chapter_metadata(plan):
    """FFmetadata text from checked integer sample boundaries, ID-safe titles."""
    segments,_=_segments(plan);sr=plan['sample_rate'];rows=[';FFMETADATA1']
    for id,a,b in segments:rows+=['[CHAPTER]',f'TIMEBASE=1/{sr}',f'START={a}',f'END={b}',f'title={id}']
    return '\n'.join(rows)+'\n'

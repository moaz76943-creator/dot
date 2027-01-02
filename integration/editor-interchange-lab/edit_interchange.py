"""Original data-only edit decision interchange (cut-only, exact 30fps).
No renderer/editor/media I/O, external dependency, execution, OTIO runtime or publishing.
"""
import argparse,csv,hashlib,io,json,re,sys
from pathlib import Path

MAX_BYTES=256*1024
MAX_SHOTS=80
MAX_FRAMES=1800
MAX_SOURCE_FRAMES=180000
ID=re.compile(r'^[A-Za-z0-9][A-Za-z0-9_-]{0,79}$')
HEX=re.compile(r'^[a-f0-9]{64}$')

def exact(obj,keys):
    if type(obj) is not dict or set(obj)!=set(keys):raise ValueError('exact record fields required')
def integer(x,lo,hi):
    if type(x) is not int or not lo<=x<=hi:raise ValueError('integer frame bound')
    return x
def ident(x):
    if type(x) is not str or not ID.fullmatch(x):raise ValueError('opaque identifier required')
    return x
def digest(x):
    if type(x) is not str or not HEX.fullmatch(x):raise ValueError('exact lowercase SHA256 required')
    return x
def canonical(x):
    return json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False).encode('ascii')
def sha(x):return hashlib.sha256(x).hexdigest()
def _pairs(seq):
    obj={}
    for k,v in seq:
        if k in obj:raise ValueError('duplicate JSON key')
        obj[k]=v
    return obj
def _constant(_):raise ValueError('nonfinite JSON number')
def parse(data):
    if type(data) is not bytes or not 0<len(data)<=MAX_BYTES:raise ValueError('bounded JSON bytes required')
    try:return json.loads(data.decode('utf-8','strict'),object_pairs_hook=_pairs,parse_constant=_constant)
    except (UnicodeError,RecursionError,OverflowError,json.JSONDecodeError) as exc:raise ValueError('invalid JSON') from exc
def list_bound(x,lo,hi):
    if type(x) is not list or not lo<=len(x)<=hi:raise ValueError('bounded list')
    return x

def compile_edit(plan_bytes,registry_bytes):
    """Create canonical interchange metadata. Source receipts are caller-trusted claims only."""
    plan=parse(plan_bytes)
    exact(plan,{'schema','fps','total_frames','origin_clock_sha256','shots'})
    if plan['schema']!='dot-edit-plan-v1' or type(plan['fps']) is not int or plan['fps']!=30:raise ValueError('exact 30fps cut-only schema')
    total=integer(plan['total_frames'],1,MAX_FRAMES);origin=digest(plan['origin_clock_sha256'])
    registry=parse(registry_bytes);exact(registry,{'sources'})
    known={}
    for src in list_bound(registry['sources'],0,MAX_SHOTS):
        exact(src,{'id','sha256','frame_count','fps','silent_visual','verification_receipt_sha256'})
        k=ident(src['id'])
        if k in known:raise ValueError('duplicate source ID')
        if type(src['fps']) is not int or src['fps']!=30 or src['silent_visual'] is not True:raise ValueError('declared silent visual 30fps source required')
        digest(src['sha256']);digest(src['verification_receipt_sha256']);integer(src['frame_count'],1,MAX_SOURCE_FRAMES)
        known[k]=src
    cursor=0;ids=set();used=set();clock=[];edits=[];pending=[]
    for shot in list_bound(plan['shots'],1,MAX_SHOTS):
        exact(shot,{'id','timeline_start','timeline_end_exclusive','engine_hint','source'})
        key=ident(shot['id']);engine=ident(shot['engine_hint'])
        if key in ids:raise ValueError('duplicate shot ID')
        ids.add(key)
        a=integer(shot['timeline_start'],0,total-1);b=integer(shot['timeline_end_exclusive'],1,total)
        if a!=cursor or b<=a:raise ValueError('timeline gap/overlap or invalid range')
        count=b-a;cursor=b
        clock.append({'shot_id':key,'start':a,'end_exclusive':b})
        item={'shot_id':key,'timeline_start':a,'timeline_end_exclusive':b,'duration_frames':count,'engine_hint':engine,'source':None}
        ref=shot['source']
        if ref is None:pending.append(key)
        else:
            exact(ref,{'id','sha256','in_frame','out_frame_exclusive'})
            source_id=ident(ref['id']);source_sha=digest(ref['sha256'])
            if source_id not in known:raise ValueError('source registry missing')
            source=known[source_id]
            if source_sha!=source['sha256']:raise ValueError('source hash differs from registry')
            n=source['frame_count'];p=integer(ref['in_frame'],0,n-1);q=integer(ref['out_frame_exclusive'],1,n)
            if q<=p or q-p!=count:raise ValueError('source range must exactly match timeline duration; no retime')
            used.add(source_id)
            item['source']={'id':source_id,'sha256':source_sha,'frame_count':n,'in_frame':p,'out_frame_exclusive':q,'head_handle_frames':p,'tail_handle_frames':n-q,'verification_receipt_sha256':source['verification_receipt_sha256']}
        edits.append(item)
    if cursor!=total or used!=set(known):raise ValueError('tail mismatch or unused registry source')
    # Clock identity deliberately excludes engine name and source bindings.
    clock_identity={'fps':30,'total_frames':total,'origin_clock_sha256':origin,'shots':clock}
    body={'schema':'dot-cut-interchange-v1','status':'UNBOUND_LAYOUT_ONLY' if pending else 'BOUND_METADATA_ONLY',
          'fps':30,'total_frames':total,'duration_rational_seconds':{'numerator':total,'denominator':30},
          'origin_clock_sha256':origin,'clock_sha256':sha(canonical(clock_identity)),
          'plan_sha256':sha(canonical(plan)),'source_registry_sha256':sha(canonical({'sources':[known[k] for k in sorted(known)]})),
          'pending_shots':pending,'edits':edits,'render_authorized':False,'assembly_authorized':False,'production_ready':False}
    return canonical(dict(body,interchange_sha256=sha(canonical(body))))

def verify_edit(packet,plan_bytes,registry_bytes):
    """Only the exact recomputed canonical bytes verify, including frame/range/hash identity."""
    if type(packet) is not bytes or packet!=compile_edit(plan_bytes,registry_bytes):raise ValueError('interchange differs from trusted inputs')
    return True

def frame_source(plan_bytes,registry_bytes,frame):
    """Read one edit mapping; never reads media or seeks any renderer."""
    obj=parse(compile_edit(plan_bytes,registry_bytes));integer(frame,0,obj['total_frames']-1)
    for e in obj['edits']:
        if e['timeline_start']<=frame<e['timeline_end_exclusive']:
            s=e['source']
            return {'timeline_frame':frame,'shot_id':e['shot_id'],'engine_hint':e['engine_hint'],'source_id':s['id'] if s else None,
                    'source_sha256':s['sha256'] if s else None,'source_frame':s['in_frame']+frame-e['timeline_start'] if s else None,
                    'status':'BOUND_METADATA_ONLY' if s else 'UNBOUND_LAYOUT_ONLY'}
    raise ValueError('frame outside edit')

def export_csv(plan_bytes,registry_bytes):
    """CSV is portable human-readable interchange view; JSON is canonical authority."""
    packet=parse(compile_edit(plan_bytes,registry_bytes));out=io.StringIO(newline='')
    fields=['interchange_sha256','clock_sha256','fps','total_frames','status','shot_id','timeline_start','timeline_end_exclusive','duration_frames','engine_hint','source_id','source_sha256','source_frame_count','source_in','source_out_exclusive','head_handle_frames','tail_handle_frames','verification_receipt_sha256']
    w=csv.DictWriter(out,fieldnames=fields,lineterminator='\n');w.writeheader()
    for e in packet['edits']:
        s=e['source'] or {}
        w.writerow({**{k:packet[k] for k in ('interchange_sha256','clock_sha256','fps','total_frames','status')},**{k:e[k] for k in ('shot_id','timeline_start','timeline_end_exclusive','duration_frames','engine_hint')},
                    'source_id':s.get('id',''),'source_sha256':s.get('sha256',''),'source_frame_count':s.get('frame_count',''),
                    'source_in':s.get('in_frame',''),'source_out_exclusive':s.get('out_frame_exclusive',''),
                    'head_handle_frames':s.get('head_handle_frames',''),'tail_handle_frames':s.get('tail_handle_frames',''),
                    'verification_receipt_sha256':s.get('verification_receipt_sha256','')})
    return out.getvalue()

def read_bounded(path):
    with Path(path).open('rb') as f:data=f.read(MAX_BYTES+1)
    if len(data)>MAX_BYTES:raise ValueError('input byte cap')
    return data
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--plan',required=True);a.add_argument('--registry',required=True);a.add_argument('--format',choices=['json','csv'],default='json');args=a.parse_args()
    p=read_bounded(args.plan);r=read_bounded(args.registry)
    if args.format=='csv':sys.stdout.write(export_csv(p,r))
    else:sys.stdout.buffer.write(compile_edit(p,r))
if __name__=='__main__':
    try:main()
    except (ValueError,TypeError,RecursionError,OSError):print('Edit input rejected.',file=sys.stderr);raise SystemExit(2)

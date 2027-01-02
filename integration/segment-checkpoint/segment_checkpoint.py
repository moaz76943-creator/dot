"""Original optional checkpoint contract for trusted single-writer local silent segments.

No renderer launch, media retrieval, automatic retry, concat or publication.
Receipt metadata cannot prove the renderer honored its claimed source clock.
"""
from __future__ import annotations
from dataclasses import dataclass
import hashlib,json,os,re,stat,tempfile
from pathlib import Path

MAX_FILE_BYTES=64*1024*1024
MAX_RECEIPT_BYTES=128*1024
MAX_TOTAL_FRAMES=18000
HEX=re.compile(r'[0-9a-f]{64}\Z')
class CheckpointError(ValueError):pass

def need(x,msg):
    if not x:raise CheckpointError(msg)
def integer(x,a,b):
    need(type(x) is int and a<=x<=b,'integer bounds');return x
def hexsha(x):
    need(type(x) is str and HEX.fullmatch(x) is not None,'exact SHA256 required');return x
def canonical(x):
    return json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(',',':'),allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def exact(x,keys):
    need(type(x) is dict and all(type(k) is str for k in x) and set(x)==set(keys),'unexpected or missing fields')

@dataclass(frozen=True)
class Plan:
    total_frames:int
    segment_frames:int
    source_closure_sha256:str
    runtime_lock_sha256:str
    encode_settings_sha256:str
    width:int
    height:int
    time_base_den:int=15360
    fps:int=30
    def __post_init__(self):
        integer(self.total_frames,1,MAX_TOTAL_FRAMES);integer(self.segment_frames,1,120)
        integer(self.width,16,1080);integer(self.height,16,1920)
        need(self.width%2==0 and self.height%2==0,'even dimensions required')
        integer(self.fps,30,30);integer(self.time_base_den,30,10000000)
        need(self.time_base_den%30==0,'integer PTS step required')
        for h in (self.source_closure_sha256,self.runtime_lock_sha256,self.encode_settings_sha256):hexsha(h)
    def record(self):
        return {'schema':'segment-plan-v1','total_frames':self.total_frames,'segment_frames':self.segment_frames,
                'source_closure_sha256':self.source_closure_sha256,'runtime_lock_sha256':self.runtime_lock_sha256,
                'encode_settings_sha256':self.encode_settings_sha256,'width':self.width,'height':self.height,
                'fps':30,'codec':'h264','pix_fmt':'yuv420p','time_base_den':self.time_base_den}
    @property
    def digest(self):return sha(canonical(self.record()))
    def ranges(self):
        return tuple((a,min(a+self.segment_frames,self.total_frames)) for a in range(0,self.total_frames,self.segment_frames))
    def require_range(self,interval):
        need(type(interval) is tuple and len(interval)==2 and all(type(x) is int for x in interval) and interval in self.ranges(),'not an exact planned range')
        return interval
    def key(self,interval):
        a,b=self.require_range(interval)
        return f'seg-{a:06d}-{b:06d}-{self.digest[:24]}'

def validate_clock(plan,interval,clock):
    """Validate claimed capture witness records from a separately trusted guard."""
    a,b=plan.require_range(interval);exact(clock,('schema','source_closure_sha256','runtime_lock_sha256','frames'))
    need(clock['schema']=='source-clock-v1' and clock['source_closure_sha256']==plan.source_closure_sha256
         and clock['runtime_lock_sha256']==plan.runtime_lock_sha256,'source/runtime witness mismatch')
    rows=clock['frames'];need(type(rows) is list and len(rows)==b-a,'capture witness count')
    for absolute,row in zip(range(a,b),rows):
        exact(row,('absolute_frame','time_num','time_den','captured_frame_sha256'))
        integer(row['absolute_frame'],absolute,absolute);integer(row['time_num'],absolute,absolute);integer(row['time_den'],30,30)
        hexsha(row['captured_frame_sha256'])
    return sha(canonical(clock))

def validate_probe(plan,interval,record):
    """Exact decoded frame PTS and media spec. Probe is trusted, not supplied by media."""
    a,b=plan.require_range(interval);n=b-a;step=plan.time_base_den//30
    exact(record,('codec','pix_fmt','width','height','fps','time_base_den','stream_count','audio_stream_count',
                  'start_pts','duration_ts','decoded_pts','first_keyframe','extradata_sha256'))
    for key,val in (('width',plan.width),('height',plan.height),('fps',30),('time_base_den',plan.time_base_den),
                    ('stream_count',1),('audio_stream_count',0),('start_pts',0),('duration_ts',n*step)):
        integer(record[key],val,val)
    need(record['codec']=='h264' and record['pix_fmt']=='yuv420p','unsupported codec/format')
    need(record['first_keyframe'] is True,'first decoded frame must be keyframe')
    hexsha(record['extradata_sha256'])
    pts=record['decoded_pts'];need(type(pts) is list and len(pts)==n,'decoded frame count mismatch')
    for i,x in enumerate(pts):integer(x,i*step,i*step)
    return record

def _directory(path):
    p=Path(path).absolute()
    need(p.resolve(strict=True)==p and stat.S_ISDIR(p.lstat().st_mode),'real local directory required')
    return p

def _regular(path,limit):
    p=Path(path).absolute();s=p.lstat()
    need(p.resolve(strict=True)==p and stat.S_ISREG(s.st_mode) and s.st_nlink==1 and 0<s.st_size<=limit,
         'bounded unlinked regular local file required')
    return p

def media_identity(path):
    p=_regular(path,MAX_FILE_BYTES);need(p.suffix=='.mp4','MP4 extension required')
    with p.open('rb') as f:
        h=hashlib.sha256();n=0
        while (chunk:=f.read(1024*1024)):
            n+=len(chunk);need(n<=MAX_FILE_BYTES,'media byte cap');h.update(chunk)
    need(n==p.stat().st_size,'media changed while hashed')
    return {'bytes':n,'sha256':h.hexdigest()}

def _unique(pairs):
    d={}
    for k,v in pairs:
        need(k not in d,'duplicate receipt key');d[k]=v
    return d

def read_receipt(path):
    p=_regular(path,MAX_RECEIPT_BYTES)
    with p.open('rb') as f:b=f.read(MAX_RECEIPT_BYTES+1)
    need(len(b)<=MAX_RECEIPT_BYTES,'receipt byte cap')
    try:d=json.loads(b,object_pairs_hook=_unique,parse_constant=lambda _: (_ for _ in ()).throw(CheckpointError('nonfinite receipt')))
    except (UnicodeError,RecursionError,OverflowError,TypeError,json.JSONDecodeError) as exc:raise CheckpointError('invalid receipt') from exc
    need(b==canonical(d),'noncanonical receipt')
    return d

def _sync_dir(p):
    fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)

class Store:
    """Single-writer local directory store, no deletion or overwrite of committed files."""
    def __init__(self,root,plan,probe):
        self.root=_directory(root);need(type(plan) is Plan,'trusted Plan required')
        need(callable(probe),'trusted fixed probe callback required')
        self.plan=plan;self.probe=probe
    def final_path(self,interval):return self.root/self.plan.key(interval)
    def create_stage(self,interval):
        key=self.plan.key(interval)
        need(not os.path.lexists(self.final_path(interval)),'final path already exists; inspect first')
        return Path(tempfile.mkdtemp(prefix='.pending-'+key+'-',dir=self.root))
    def _verify_media(self,interval,path):
        before=media_identity(path)
        record=validate_probe(self.plan,interval,self.probe(path))
        need(media_identity(path)==before,'media changed while probing')
        return before,record
    def commit(self,interval,stage,clock):
        a,b=self.plan.require_range(interval);key=self.plan.key(interval);stage=_directory(stage)
        final=self.final_path(interval)
        need(stage.parent==self.root and stage.name.startswith('.pending-'+key+'-'),'wrong staging directory')
        need(not os.path.lexists(final),'committed path exists; refuse overwrite')
        need({p.name for p in stage.iterdir()}=={'media.mp4'},'stage must contain exactly a finalized media file')
        clock_hash=validate_clock(self.plan,interval,clock)
        clock=json.loads(canonical(clock))  # snapshot trusted capture metadata before callback
        identity,record=self._verify_media(interval,stage/'media.mp4')
        d={'schema':'segment-checkpoint-v1','plan_sha256':self.plan.digest,'plan':self.plan.record(),
           'start_frame':a,'end_frame_exclusive':b,'source_clock':clock,'source_clock_sha256':clock_hash,
           'media':identity,'probe':record,'production_ready':False,'assembly_authorized':False}
        raw=canonical(d);need(len(raw)<=MAX_RECEIPT_BYTES,'receipt byte cap')
        # Flush finalized media then receipt and directory. The manifest and media
        # become visible together by single filesystem directory rename.
        with (stage/'media.mp4').open('rb') as f:os.fsync(f.fileno())
        with (stage/'receipt.json').open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
        _sync_dir(stage)
        need(not os.path.lexists(final),'final appeared before commit')
        os.rename(stage,final);_sync_dir(self.root)
        return final
    def inspect(self,interval):
        a,b=self.plan.require_range(interval);final=self.final_path(interval)
        if not os.path.lexists(final):return {'status':'MISSING','reuse':False}
        try:
            p=_directory(final)
            need({x.name for x in p.iterdir()}=={'media.mp4','receipt.json'},'committed file set differs')
            d=read_receipt(p/'receipt.json')
            exact(d,('schema','plan_sha256','plan','start_frame','end_frame_exclusive','source_clock','source_clock_sha256','media','probe','production_ready','assembly_authorized'))
            need(d['schema']=='segment-checkpoint-v1' and d['plan_sha256']==self.plan.digest
                 and canonical(d['plan'])==canonical(self.plan.record()),'plan mismatch')
            integer(d['start_frame'],a,a);integer(d['end_frame_exclusive'],b,b)
            need(d['production_ready'] is False and d['assembly_authorized'] is False,'invalid receipt authority')
            need(validate_clock(self.plan,interval,d['source_clock'])==d['source_clock_sha256'],'clock receipt mismatch')
            # Check saved media identity BEFORE parsing any changed file again.
            exact(d['media'],('bytes','sha256'));integer(d['media']['bytes'],1,MAX_FILE_BYTES);hexsha(d['media']['sha256'])
            need(media_identity(p/'media.mp4')==d['media'],'media receipt identity mismatch')
            validate_probe(self.plan,interval,d['probe'])
            identity,record=self._verify_media(interval,p/'media.mp4')
            need(d['media']==identity and canonical(d['probe'])==canonical(record),'media/probe receipt mismatch')
            return {'status':'EXACT_COMMITTED_SEGMENT','reuse':True,'media_sha256':identity['sha256']}
        except (OSError,ValueError,TypeError,OverflowError,RecursionError) as exc:
            return {'status':'HOLD_INVALID_COMMITTED_SEGMENT','reuse':False,'error':str(exc)[:180]}

"""Optional fixed local ffprobe adapter for a caller-authorized trusted file."""
import hashlib,json,os,selectors,subprocess,time
from pathlib import Path
from segment_checkpoint import CheckpointError,need,_regular,MAX_FILE_BYTES,hexsha

EXE=Path('/usr/bin/ffprobe')
MAX_OUTPUT=512*1024
TIMEOUT=30.0

def _bounded_run(args):
    """Drain stdout/stderr with explicit wall and byte bounds."""
    env={'PATH':'/usr/bin:/bin','LANG':'C','LC_ALL':'C','TZ':'UTC'}
    deadline=time.monotonic()+TIMEOUT
    with subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,stdin=subprocess.DEVNULL,
                          close_fds=True,env=env) as p, selectors.DefaultSelector() as sel:
        data={p.stdout:bytearray(),p.stderr:bytearray()}
        for f in data:sel.register(f,selectors.EVENT_READ)
        try:
            while sel.get_map():
                remaining=deadline-time.monotonic()
                need(remaining>0,'ffprobe timeout')
                for key,_ in sel.select(remaining):
                    f=key.fileobj;chunk=os.read(f.fileno(),16384)
                    if not chunk:sel.unregister(f);continue
                    data[f].extend(chunk);need(len(data[f])<=MAX_OUTPUT,'ffprobe output exceeds bound')
            remaining=deadline-time.monotonic();need(remaining>0,'ffprobe timeout')
            need(p.wait(timeout=remaining)==0 and not data[p.stderr],'ffprobe decode failed or emitted error')
            return bytes(data[p.stdout])
        except BaseException:
            p.kill();p.wait();raise

def _int_field(s,k):
    v=s.get(k)
    if type(v) is int:return v
    if type(v) is str and len(v)<=15 and v.isascii() and v.lstrip('-').isdigit():return int(v)
    raise CheckpointError('missing integer ffprobe field '+k)

def normalized(raw):
    """Map actual decoded frame inventory, not packet count or duration guesses."""
    try:d=json.loads(raw)
    except (ValueError,UnicodeError,RecursionError) as e:raise CheckpointError('invalid ffprobe JSON') from e
    need(type(d) is dict,'ffprobe object required')
    streams=d.get('streams',[]);frames=d.get('frames',[])
    need(type(streams) is list and len(streams)==1 and type(frames) is list and 1<=len(frames)<=120,'one bounded video stream required')
    s=streams[0];need(type(s) is dict and s.get('codec_type')=='video','silent video only')
    need(all(type(f) is dict for f in frames),'frame objects required')
    need(s.get('avg_frame_rate')=='30/1' and s.get('r_frame_rate')=='30/1','30fps CFR required')
    tb=s.get('time_base','');need(type(tb) is str,'timebase string required');tb=tb.split('/')
    need(len(tb)==2 and tb[0]=='1' and 0<len(tb[1])<=8 and tb[1].isdigit(),'integer reciprocal timebase required')
    den=int(tb[1]);need(den>=30 and den%30==0,'integral timestamp step required')
    step=den//30;n=len(frames)
    need(_int_field(s,'nb_frames')==n,'container/decoded count mismatch')
    pts=[]
    for i,f in enumerate(frames):
        need(f.get('media_type')=='video','decoded non-video frame')
        actual=_int_field(f,'pts')
        need(actual==i*step and _int_field(f,'best_effort_timestamp')==actual,'decoded PTS mismatch')
        # FFprobe versions call decoded frame duration either duration or pkt_duration.
        duration_key='duration' if 'duration' in f else 'pkt_duration'
        need(_int_field(f,duration_key)==step,'decoded frame duration mismatch')
        pts.append(actual)
    extra=s.get('extradata_hash','');need(type(extra) is str and extra.startswith('SHA256:'),'extradata digest missing')
    return {'codec':s.get('codec_name'),'pix_fmt':s.get('pix_fmt'),'width':_int_field(s,'width'),'height':_int_field(s,'height'),
            'fps':30,'time_base_den':den,'stream_count':1,'audio_stream_count':0,
            'start_pts':_int_field(s,'start_pts'),'duration_ts':_int_field(s,'duration_ts'),
            'decoded_pts':pts,'first_keyframe':_int_field(frames[0],'key_frame')==1,
            'extradata_sha256':hexsha(extra[7:].lower())}

def fixed_probe(expected_binary_sha256):
    """Use only fixed installed ffprobe and caller's independently trusted runtime pin."""
    expected=hexsha(expected_binary_sha256)
    def check(path):
        exe=_regular(EXE,MAX_FILE_BYTES)
        with exe.open('rb') as f:need(hashlib.file_digest(f,'sha256').hexdigest()==expected,'ffprobe runtime pin mismatch')
        p=_regular(path,MAX_FILE_BYTES);need(p.suffix=='.mp4','MP4 required')
        try:
            b=_bounded_run([str(exe),'-v','error','-protocol_whitelist','file','-f','mov','-enable_drefs','0','-use_absolute_path','0',
                            '-show_streams','-show_frames','-show_data_hash','sha256','-show_entries',
                            'stream=codec_type,codec_name,pix_fmt,width,height,avg_frame_rate,r_frame_rate,time_base,start_pts,duration_ts,nb_frames,extradata_hash:frame=media_type,key_frame,pts,best_effort_timestamp,duration,pkt_duration',
                            '-of','json','-i',str(p)])
            return normalized(b)
        except (OSError,subprocess.SubprocessError,TypeError,AttributeError,KeyError) as exc:
            raise CheckpointError('fixed ffprobe failed') from exc
    return check

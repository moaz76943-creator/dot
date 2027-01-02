"""Original exact-packet/clock/PCM proof for one authorized local AAC source (MIT)."""
from __future__ import annotations
import contextlib
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import tempfile
import time
from fractions import Fraction

SOURCE_SHA='cd6a129f1935e2068d15c09ffc4b61f0209c8d64995f305dfe6613da73b778df'
SOURCE_BYTES=7918967
TOOLS={'/usr/bin/ffmpeg':'51ed6e2755d9e0a99607670e0783784be02bde417c933e7fc41ec5693b450983',
       '/usr/bin/ffprobe':'026397cbb06826b42acfaf121526b77b4b08645ef4dd394a43ac0d0b8233f5b1'}
MOV_ONLY=['-protocol_whitelist','file','-f','mov','-enable_drefs','0','-use_absolute_path','0','-ignore_editlist','0']
MAX_INPUT=16<<20
MAX_PROBE=8<<20
MAX_PCM=64<<20
MAX_PACKETS=6000
SIGNATURE=('codec_name','codec_tag_string','profile','sample_fmt','sample_rate','channels','channel_layout','time_base','extradata_size','extradata_hash')
TRIM=('initial_padding','trailing_padding','seek_preroll')
HASH=re.compile(r'[0-9a-f]{64}\Z')
NUM=re.compile(r'-?[0-9]{1,12}\Z')

class Held(ValueError):pass

def need(ok,reason):
    if not ok:raise Held(reason)

def sha(data):return hashlib.sha256(data).hexdigest()

def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()

def fingerprint(value):return sha(canonical(value))

def number(value,lo=-10**10,hi=10**10):
    need(type(value) in (int,str) and NUM.fullmatch(str(value)) is not None,'invalid integer field')
    n=int(value);need(lo<=n<=hi,'integer field out of bounds');return n

def data_hash(value):
    need(type(value) is str and value.startswith('SHA256:') and HASH.fullmatch(value[7:].lower()) is not None,'missing payload SHA256')
    return value[7:].lower()

def file_digest_handle(f):
    f.seek(0);h=hashlib.file_digest(f,'sha256').hexdigest();f.seek(0);return h

def _safe_copy_path(path, *, exists):
    p=Path(path).absolute();parent=p.parent
    need(parent.parent==Path('/tmp') and re.fullmatch(r'dot-audio-copy-[A-Za-z0-9_-]{8,32}',parent.name) is not None
         and p.name=='copy.m4a' and parent.resolve(strict=True)==parent,'fixed owned copy target required')
    st=parent.lstat();need(stat.S_ISDIR(st.st_mode) and stat.S_IMODE(st.st_mode)==0o700 and st.st_uid==os.getuid(),'private copy directory required')
    if exists:
        need(p.resolve(strict=True)==p and stat.S_ISREG(p.lstat().st_mode),'copy must be regular unlinked file')
    else:
        need(not os.path.lexists(p),'copy target must not exist')
    return p

@dataclass(frozen=True)
class _PinnedInput:
    path:Path
    handle:object
    role:str
    expected_sha:str
    expected_bytes:int

    def check(self):
        need(self.role in ('original','copy') and self.path.resolve(strict=True)==self.path,'invalid exact input role/path')
        if self.role=='original':
            need(self.expected_sha==SOURCE_SHA and self.expected_bytes==SOURCE_BYTES,'source pin is fixed')
        else:
            _safe_copy_path(self.path,exists=True)
        st=os.fstat(self.handle.fileno());current=self.path.lstat()
        need(stat.S_ISREG(st.st_mode) and stat.S_ISREG(current.st_mode) and st.st_size==self.expected_bytes
             and (st.st_dev,st.st_ino)==(current.st_dev,current.st_ino) and 0<st.st_size<=MAX_INPUT,'bounded file identity changed')
        need(file_digest_handle(self.handle)==self.expected_sha,'exact bytes changed')

@contextlib.contextmanager
def _open_exact(path,expected_sha=SOURCE_SHA,expected_bytes=SOURCE_BYTES,*,role='original'):
    """Internal: exact known source or freshly owned copy only, never arbitrary paths/URL."""
    p=Path(path).absolute();need(role in ('original','copy') and p.resolve(strict=True)==p and p.suffix.lower() in ('.mp4','.m4a'),'linked/nonlocal/unsupported file')
    if role=='original':need(expected_sha==SOURCE_SHA and expected_bytes==SOURCE_BYTES,'source pin is fixed')
    else:_safe_copy_path(p,exists=True)
    need(type(expected_sha) is str and HASH.fullmatch(expected_sha) is not None and type(expected_bytes) is int and 0<expected_bytes<=MAX_INPUT,'bounded expected identity required')
    with os.fdopen(os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as f:
        obj=_PinnedInput(p,f,role,expected_sha,expected_bytes);obj.check();yield obj;obj.check()

def verify_tools():
    for path,pin in TOOLS.items():
        p=Path(path);need(p.resolve(strict=True)==p and stat.S_ISREG(p.lstat().st_mode),'tool not exact regular')
        with p.open('rb') as f:need(hashlib.file_digest(f,'sha256').hexdigest()==pin,'tool identity mismatch')

def _command(operation,source,output=None):
    # Exact enum; no caller-supplied argv, tool, protocol, format or output path.
    need(type(operation) is str and operation in ('probe','pcm','copy'),'unapproved media operation')
    need(type(source) is _PinnedInput,'exact input capability required')
    fdpath=f'/proc/self/fd/{source.handle.fileno()}'
    if operation=='copy':
        need(source.role=='original' and output is not None,'copy requires original and fresh private output')
        dest=_safe_copy_path(output,exists=False)
        return '/usr/bin/ffmpeg',['-v','error','-nostdin','-n','-copyts',*MOV_ONLY,'-i',fdpath,'-map','0:a:0','-vn','-sn','-dn','-c:a','copy','-map_metadata','-1','-map_chapters','-1','-avoid_negative_ts','disabled','-use_editlist','1','-movflags','+faststart','-f','mp4',str(dest)],1024
    need(output is None,'no output path for inspection')
    if operation=='probe':
        return '/usr/bin/ffprobe',['-v','error',*MOV_ONLY,'-select_streams','a','-show_streams','-show_format','-show_packets','-show_data_hash','sha256','-of','json','-i',fdpath],MAX_PROBE
    return '/usr/bin/ffmpeg',['-v','error','-nostdin','-threads','1',*MOV_ONLY,'-i',fdpath,'-map','0:a:0','-vn','-sn','-dn','-c:a','pcm_f32le','-f','f32le','-'],MAX_PCM

def _run(operation,source,*,output=None):
    tool,args,limit=_command(operation,source,output)
    source.check();verify_tools()
    try:
        c=subprocess.run([tool,*args],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30,check=False,
                         pass_fds=(source.handle.fileno(),),env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8','TZ':'UTC'})
    except subprocess.SubprocessError:raise Held('bounded media command failed') from None
    need(c.returncode==0 and len(c.stdout)<=limit,'media command refused or excessive output')
    source.check()
    return c.stdout

def _skip(row):
    side=row.get('side_data_list',[]);need(type(side) is list and len(side)<=1,'unsupported packet side data')
    if not side:return []
    item=side[0]
    need(type(item) is dict and set(item)=={'side_data_type','skip_samples','discard_padding','skip_reason','discard_reason'} and item['side_data_type']=='Skip Samples','unsupported packet priming data')
    return [number(item['skip_samples'],0,100000),number(item['discard_padding'],0,100000),
            number(item['skip_reason'],0,255),number(item['discard_reason'],0,255)]

def parse_probe(raw):
    need(type(raw) is dict and type(raw.get('streams')) is list and len(raw['streams'])==1,'exactly one selected audio stream required')
    s=raw['streams'][0];fmt=raw.get('format',{})
    need(type(s) is dict and s.get('codec_type')=='audio' and s.get('codec_name')=='aac' and s.get('codec_tag_string')=='mp4a','AAC in MP4 required')
    need(type(fmt) is dict and 'mp4' in fmt.get('format_name','').split(','),'unexpected container')
    sig={k:s.get(k) for k in SIGNATURE}
    need(all(sig[k] is not None for k in SIGNATURE),'incomplete codec/timing signature')
    need(type(sig['profile']) is str and len(sig['profile'])<=32 and sig['sample_fmt']=='fltp' and sig['channel_layout'] in ('mono','stereo'),'unsupported AAC profile/sample layout')
    sig['sample_rate']=number(sig['sample_rate'],8000,96000);sig['channels']=number(sig['channels'],1,2)
    need(sig['channel_layout']==('mono' if sig['channels']==1 else 'stereo'),'inconsistent channel layout')
    sig['extradata_size']=number(sig['extradata_size'],1,4096);sig['extradata_hash']=data_hash(sig['extradata_hash'])
    need(type(sig['time_base']) is str and len(sig['time_base'])<=30,'invalid time base')
    tb=Fraction(sig['time_base']);need(tb>0 and tb==Fraction(1,sig['sample_rate']),'sample-aligned audio time base required')
    start=number(s.get('start_pts'));duration=number(s.get('duration_ts'),1,90*sig['sample_rate'])
    trim={k:None if k not in s else number(s[k],0,100000) for k in TRIM}
    packets=raw.get('packets');need(type(packets) is list and 1<=len(packets)<=MAX_PACKETS,'bounded packet inventory')
    if 'nb_frames' in s:need(number(s['nb_frames'],1,MAX_PACKETS)==len(packets),'packet inventory mismatch')
    idx=number(s.get('index'),0,100);seq=[];previous=None
    for p in packets:
        need(type(p) is dict and p.get('codec_type')=='audio' and number(p.get('stream_index'),0,100)==idx,'unexpected packet stream')
        pts=number(p.get('pts'));dts=number(p.get('dts'));dur=number(p.get('duration'),1,4096)
        need(pts==dts and (previous is None or pts==previous),'noncontiguous AAC clock')
        need(type(p.get('flags')) is str and re.fullmatch(r'[A-Z_]{1,8}',p['flags']) is not None,'invalid packet flags')
        seq.append({'pts':pts,'dts':dts,'duration':dur,'size':number(p.get('size'),1,1<<20),'flags':p['flags'],'sha256':data_hash(p.get('data_hash')),'skip':_skip(p)})
        previous=pts+dur
    need(seq[0]['pts']<=start and start+duration<=previous,'stream start/end inconsistent with packets')
    return {'signature':sig,'stream_start_pts':start,'stream_duration_ts':duration,'stream_end_pts':start+duration,'stream_padding':trim,'packets':seq}

def probe(f):
    data=_run('probe',f)
    return parse_probe(json.loads(data))

def pcm_fingerprint(f,meta):
    # No resample/channel remap, decode only. No media file created by this step.
    out=_run('pcm',f)
    frame_bytes=4*meta['signature']['channels'];need(len(out)>0 and len(out)%frame_bytes==0,'invalid decoded PCM sample inventory')
    return {'format':'f32le','sample_rate':meta['signature']['sample_rate'],'channels':meta['signature']['channels'],'samples_per_channel':len(out)//frame_bytes,'bytes':len(out),'sha256':sha(out)}

def compact(meta):
    p=meta['packets'];return {k:v for k,v in meta.items() if k!='packets'} | {
        'count':len(p),'packet_payload_sha256_sequence':fingerprint([x['sha256'] for x in p]),
        'packet_clock_sha256_sequence':fingerprint([[x[k] for k in ('pts','dts','duration')] for x in p]),
        'packet_side_data_sha256_sequence':fingerprint([[x['flags'],x['skip']] for x in p]),
        'packet_full_sha256_sequence':fingerprint(p),'first_packet':p[0],'last_packet':p[-1],
        'packet_start_pts':p[0]['pts'],'packet_end_pts':p[-1]['pts']+p[-1]['duration'],
        'skip_entries':[{'index':i,'skip_samples':x['skip'][0],'discard_padding':x['skip'][1],'skip_reason':x['skip'][2],'discard_reason':x['skip'][3]} for i,x in enumerate(p) if x['skip']]}

def compare(a,b,pa=None,pb=None):
    ap,bp=a['packets'],b['packets'];checks={
        'codec_and_extradata':a['signature']==b['signature'],
        'absolute_stream_clock':all(a[k]==b[k] for k in ('stream_start_pts','stream_duration_ts','stream_end_pts')),
        'stream_padding_fields':a['stream_padding']==b['stream_padding'],
        'packet_inventory_and_payloads':[(x['size'],x['sha256']) for x in ap]==[(x['size'],x['sha256']) for x in bp],
        'absolute_packet_pts_dts_duration':[[x[k] for k in ('pts','dts','duration')] for x in ap]==[[x[k] for k in ('pts','dts','duration')] for x in bp],
        'packet_flags_and_skip_discard':[[x['flags'],x['skip']] for x in ap]==[[x['flags'],x['skip']] for x in bp],
        'decoded_pcm_exact':pa==pb if pa is not None and pb is not None else None}
    return {'status':'PASS_OBSERVED_AUDIO_IDENTITY' if all(v is True for v in checks.values()) else 'HOLD_AUDIO_IDENTITY_UNPROVEN_OR_DIFFERENT','checks':checks,'production_ready':False,'release_approved':False,'publish':False}

def audit(source):
    """Single authorized copy attempt; no retry, re-encoding or release."""
    report={'scope':'EXACT_EXISTING_PRIVATE_AAC_COPY_ONLY','source_sha256':SOURCE_SHA,'source_bytes':SOURCE_BYTES,
            'tool_sha256':{Path(k).name:v for k,v in TOOLS.items()},'copy_attempts':0,'production_ready':False,
            'release_approved':False,'publish':False,'status':'HOLD','timings_seconds':{}}
    t= time.monotonic();tmp=None
    try:
        with _open_exact(source,SOURCE_SHA,SOURCE_BYTES) as orig:
            verify_tools();ts=time.monotonic();a=probe(orig);report['timings_seconds']['source_probe']=time.monotonic()-ts;report['source_audio']=compact(a)
            tmp=Path(tempfile.mkdtemp(prefix='dot-audio-copy-',dir='/tmp'));out=tmp/'copy.m4a'
            report['copy_attempts']=1;ts=time.monotonic()
            _run('copy',orig,output=out)
            report['timings_seconds']['copy_only']=time.monotonic()-ts
            need(out.resolve(strict=True)==out and stat.S_ISREG(out.lstat().st_mode) and 0<out.stat().st_size<=MAX_INPUT,'bad copy output')
            with out.open('rb') as f:copy_sha=hashlib.file_digest(f,'sha256').hexdigest()
            report['copy_sha256']=copy_sha;report['copy_bytes']=out.stat().st_size
            with _open_exact(out,copy_sha,report['copy_bytes'],role='copy') as copied:
                ts=time.monotonic();b=probe(copied);report['timings_seconds']['copy_probe']=time.monotonic()-ts;report['copy_audio']=compact(b)
                ts=time.monotonic();pa=pcm_fingerprint(orig,a);pb=pcm_fingerprint(copied,b);report['timings_seconds']['decoded_pcm_both']=time.monotonic()-ts
                report['source_pcm']=pa;report['copy_pcm']=pb;report.update(compare(a,b,pa,pb))
        report['source_unchanged']=True;report['copy_unchanged_during_checks']=True
    except (Held,OSError,ValueError,KeyError,TypeError,ZeroDivisionError) as e:
        report['status']='HOLD_AUDIO_PROOF_FAILED';report['failure_class']=type(e).__name__
        if isinstance(e,Held):report['failure_reason']=str(e)
        report['source_unchanged']=False # not certified if transaction failed
    finally:
        if tmp is not None:
            # Delete only the known private generated artifact; no existing source touched.
            candidate=tmp/'copy.m4a';candidate.unlink(missing_ok=True);tmp.rmdir()
        report['copy_retained']=False;report['elapsed_seconds']=time.monotonic()-t
    report['limitations']=['FFmpeg demuxed clock with edit lists applied; raw container edit-list atom equivalence not proven.',
                           'Absent initial/trailing padding is UNKNOWN, not evidence of absence; observed skip/discard compared.',
                           'PCM identity applies to pinned decoder and f32le output only; no complete A/V sync, loudness, or publication QA.']
    return report

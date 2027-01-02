"""Data-only compatibility and exact join-receipt validator. No media I/O or command execution."""
from __future__ import annotations
import hashlib
import re

MAX_SEGMENTS=64
MAX_TOTAL_FRAMES=18000
MAX_AVCC=4096
HEX64=re.compile(r'[0-9a-f]{64}\Z')
MD5=re.compile(r'[0-9a-f]{32}\Z')
TEXT=re.compile(r'[A-Za-z0-9_ :./-]{1,64}\Z')
SIG_FIELDS={'codec_name','codec_type','codec_tag','profile','level','pix_fmt','width','height',
            'r_frame_rate','avg_frame_rate','time_base_den','sample_aspect_ratio','field_order',
            'has_b_frames','color_range','color_space','color_transfer','color_primaries','chroma_location'}
REC_FIELDS={'signature','avcc','extradata_sha256','media_sha256','stream_count','audio_stream_count','duration_ts',
            'decoded_pts','decoded_md5','decoder_exit_code','decoder_warnings'}
class JoinError(ValueError):pass

def need(cond,msg):
    if not cond:raise JoinError(msg)
def exact(x,fields):
    need(type(x) is dict and all(type(k) is str for k in x) and set(x)==fields,'missing/unexpected fields')
def integer(x,a,b):
    need(type(x) is int and a<=x<=b,'invalid integer field');return x
def hexsha(x):
    need(type(x) is str and HEX64.fullmatch(x) is not None,'SHA256 required');return x
def sha(b):return hashlib.sha256(b).hexdigest()

def _rbsp(nal,typ):
    need(type(nal) is bytes and 2<=len(nal)<=2048 and nal[0]&128==0 and nal[0]&31==typ and nal[0]&96!=0,'invalid parameter NAL')
    out=bytearray();zeros=0;i=1
    while i<len(nal):
        v=nal[i]
        if zeros>=2:
            if v==3:
                need(i+1<len(nal) and nal[i+1]<=3,'invalid emulation prevention')
                zeros=0;i+=1;continue
            need(v>=3,'unescaped emulation sequence')
        out.append(v);zeros=zeros+1 if v==0 else 0;i+=1
    need(out and out[-1]!=0,'invalid RBSP trailing bits')
    bits=''.join(f'{v:08b}' for v in out)
    # Final stop bit and alignment zeros are not part of the syntax payload.
    return bits[:bits.rfind('1')]

class Bits:
    def __init__(self,bits):self.bits=bits;self.pos=0
    def take(self,n):
        need(0<=n<=32 and self.pos+n<=len(self.bits),'truncated syntax')
        s=self.bits[self.pos:self.pos+n];self.pos+=n;return int(s,2) if n else 0
    def ue(self):
        z=0
        while self.take(1)==0:
            z+=1;need(z<=16,'overlong Exp-Golomb')
        return (1<<z)-1+self.take(z)
    def se(self):
        x=self.ue();return (x+1)//2 if x&1 else -(x//2)

def parse_avcc(data):
    """Exactly one length-prefixed SPS and PPS; no multiple parameter-set IDs.

    Optional high-profile extension bytes supported only with no SPS extension NALs.
    This is a deliberately narrow parser, not a complete H.264 bitstream validator.
    """
    need(type(data) is bytes and 12<=len(data)<=MAX_AVCC,'bounded avcC required')
    need(data[0]==1 and data[4]&252==252 and data[4]&3==3 and data[5]==225,'unsupported avcC header or NAL size/count')
    def read_nal(i):
        need(i+2<=len(data),'truncated NAL length');n=int.from_bytes(data[i:i+2],'big')
        need(2<=n<=2048 and i+2+n<=len(data),'truncated or oversized NAL')
        return data[i+2:i+2+n],i+2+n
    sps,i=read_nal(6);need(i<len(data) and data[i]==1,'one PPS required')
    pps,i=read_nal(i+1);extra=data[i:]
    if extra:
        need(len(extra)==4 and extra[0]&252==252 and extra[1]&248==248 and extra[2]&248==248 and extra[3]==0,
             'unsupported avcC extension')
    sp=_rbsp(sps,7);pp=_rbsp(pps,8)
    bs=Bits(sp);profile,compat,level=bs.take(8),bs.take(8),bs.take(8)
    need((profile,compat,level)==tuple(data[1:4]),'SPS header identity mismatch')
    sid=integer(bs.ue(),0,31)
    need(bs.pos<len(sp),'incomplete SPS syntax')
    bp=Bits(pp);pid=integer(bp.ue(),0,255);seq=integer(bp.ue(),0,31)
    need(seq==sid,'PPS references another SPS')
    return {'header':data[:6],'sps':sps,'pps':pps,'pps_payload':pp,'sps_id':sid,'pps_id':pid,'extension':extra}

def _narrow_pps(q):
    """Only L0 default active reference-count field may vary.

    Parse prefix through L0, require slice-group count zero, parse remaining
    mandatory fields as a sanity bound, retain exact prefix and tail payload bits.
    The remaining optional payload is compared verbatim. Actual error-free full
    decoding is independently mandatory; this cannot verify all syntax.
    """
    bits=q['pps_payload'];b=Bits(bits)
    integer(b.ue(),0,255);integer(b.ue(),0,31);b.take(1);b.take(1)
    need(b.ue()==0,'slice groups unsupported by narrow route')
    start=b.pos;l0=integer(b.ue(),0,31);end=b.pos
    integer(b.ue(),0,31)  # L1 must be unchanged (exact tail)
    b.take(1);integer(b.take(2),0,2)
    for _ in range(3):integer(b.se(),-64,64)
    b.take(1);b.take(1);b.take(1)
    return q['pps'][0],bits[:start],l0,bits[end:]

def narrow_pair(a,b):
    """Return L0 counts only if all other avcC/SPS/PPS payload bits are equal."""
    x,y=parse_avcc(a),parse_avcc(b)
    for k in ('header','sps','sps_id','pps_id','extension'):need(x[k]==y[k],'incompatible '+k)
    h,p,l0,t=_narrow_pps(x);H,P,L0,T=_narrow_pps(y)
    need(h==H and p==P and t==T,'PPS differs outside L0 default ref-count')
    return l0,L0

def signature(q):
    exact(q,SIG_FIELDS)
    need(q['codec_name']=='h264' and q['codec_type']=='video' and q['codec_tag']=='avc1' and q['pix_fmt']=='yuv420p'
         and q['r_frame_rate']=='30/1' and q['avg_frame_rate']=='30/1' and q['field_order']=='progressive','unsupported stream identity')
    integer(q['width'],16,1080);integer(q['height'],16,1920)
    need(q['width']%2==0 and q['height']%2==0,'even raster required')
    integer(q['level'],1,255);integer(q['has_b_frames'],0,16)
    den=integer(q['time_base_den'],30,10000000);need(den%30==0,'nonintegral native PTS step')
    for k in ('profile','sample_aspect_ratio','color_range','color_space','color_transfer','color_primaries','chroma_location'):
        v=q[k]
        need((v is None and k!='profile') or (type(v) is str and TEXT.fullmatch(v) is not None),'invalid stream metadata')
    return den//30

def record(r):
    """Validate separately trusted decoder receipt; no rendered-pixel claims from metadata alone."""
    exact(r,REC_FIELDS);step=signature(r['signature'])
    parse_avcc(r['avcc']);need(hexsha(r['extradata_sha256'])==sha(r['avcc']),'extradata digest mismatch');hexsha(r['media_sha256'])
    integer(r['stream_count'],1,1);integer(r['audio_stream_count'],0,0);integer(r['decoder_exit_code'],0,0)
    need(type(r['decoder_warnings']) is list and not r['decoder_warnings'],'decoder warnings or missing warning evidence')
    md5=r['decoded_md5'];pts=r['decoded_pts']
    need(type(md5) is list and 1<=len(md5)<=MAX_TOTAL_FRAMES and all(type(x) is str and MD5.fullmatch(x) is not None for x in md5),'bounded full decoded MD5 sequence required')
    need(type(pts) is list and len(pts)==len(md5),'missing decoded timestamps')
    for i,t in enumerate(pts):integer(t,i*step,i*step)
    integer(r['duration_ts'],len(md5)*step,len(md5)*step)
    return len(md5)

def plan_join(segments,*,allow_narrow_annexb=False):
    need(type(allow_narrow_annexb) is bool,'explicit optional route flag required')
    need(type(segments) is list and 2<=len(segments)<=MAX_SEGMENTS,'bounded segment list required')
    total=0;base=segments[0];changes=[]
    for i,r in enumerate(segments):
        total+=record(r);need(total<=MAX_TOTAL_FRAMES,'total frame cap')
        need(r['signature']==base['signature'],'incompatible stream identity')
        if r['avcc']!=base['avcc']:
            need(allow_narrow_annexb,'strict path requires identical parameter sets')
            x,y=narrow_pair(base['avcc'],r['avcc'])
            need(x!=y,'extradata differs without permitted L0 variation')
            changes.append({'segment_index':i,'l0_default_ref_minus_one':y,'base_l0_default_ref_minus_one':x})
    return {'method':'annexb-copy' if changes else 'strict-copy','expected_frames':total,'narrow_differences':changes,
            'execution_authorized':False,'production_ready':False}

def verify_join(segments,output,*,method,reencoded,allow_narrow_annexb=False,in_band_parameter_sets=False):
    """Reject mismatch; no fallback reencode. Caller proves execution separately."""
    p=plan_join(segments,allow_narrow_annexb=allow_narrow_annexb)
    need(type(method) is str and method==p['method'] and reencoded is False,'wrong join method or reencode')
    need(type(in_band_parameter_sets) is bool and (method!='annexb-copy' or in_band_parameter_sets),'missing explicit in-band parameter-set evidence')
    n=record(output);base=segments[0]
    need(output['signature']==base['signature'] and output['avcc']==base['avcc'],'joined stream identity differs')
    need(n==p['expected_frames'],'joined frame count mismatch')
    expected=[h for r in segments for h in r['decoded_md5']]
    need(output['decoded_md5']==expected,'decoded ordered frame MD5 mismatch')
    return {'status':'EXACT_DECODED_JOIN_RECEIPT_MATCH','method':method,'frames':n,'decoded_md5_sequence_sha256':sha(('\n'.join(expected)+'\n').encode('ascii')),
            'native_pts_exact':True,'zero_decoder_warnings':True,'production_ready':False,'publication_authorized':False,'fallback_reencode':False}

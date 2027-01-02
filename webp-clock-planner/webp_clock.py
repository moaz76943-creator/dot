"""Strict animated WebP clock planning for independently admitted exported slots.
No filesystem, network, decoder, encoder or publication authority.
"""
from dataclasses import dataclass
from fractions import Fraction
import hashlib

MAX_BYTES=32*1024*1024
MAX_FRAMES=10000
MAX_DIM=8192
MAX_CHUNKS=MAX_FRAMES*3+10
MAX_DURATION=0xffffff

def fail(reason):raise ValueError(reason)
def digest(b):return hashlib.sha256(b).hexdigest()
def uint(b,p,n):return int.from_bytes(b[p:p+n],'little')
def nearest(v):return (2*v.numerator+v.denominator)//(2*v.denominator)
def valid_digest(s):return type(s) is str and len(s)==64 and all(x in '0123456789abcdef' for x in s)

@dataclass(frozen=True)
class Chunk:
    tag:bytes
    start:int
    end:int

@dataclass(frozen=True)
class Frame:
    duration_offset:int
    duration_ms:int
    payload_sha256:str
    rect:tuple

def chunks(data,start,end):
    """No gaps, overlap, unbounded sizes, nonzero pad, or trailing bytes."""
    p=start;n=0
    while p<end:
        n+=1
        if n>MAX_CHUNKS or end-p<8:fail('chunk count/header')
        size=uint(data,p+4,4);a=p+8;b=a+size;after=b+(size&1)
        if b>end or after>end:fail('chunk exceeds containing bounds')
        if size&1 and data[b]!=0:fail('nonzero RIFF padding')
        yield Chunk(data[p:p+4],a,b);p=after
    if p!=end:fail('chunk boundary')

def bitstream_dimensions(data,c):
    n=c.end-c.start;a=c.start
    if c.tag==b'VP8L':
        if n<6 or data[a]!=0x2f:fail('lossless header')
        header=uint(data,a+1,4)
        if header>>29:fail('unsupported lossless version')
        return (1+(header&0x3fff),1+((header>>14)&0x3fff),bool((header>>28)&1))
    if c.tag==b'VP8 ':
        if n<11 or data[a]&1 or data[a+3:a+6]!=b'\x9d\x01\x2a':fail('lossy keyframe header')
        return (uint(data,a+6,2)&0x3fff,uint(data,a+8,2)&0x3fff,False)
    fail('unsupported image bitstream')

def inspect(data):
    if type(data) is not bytes or not 12<=len(data)<=MAX_BYTES or data[:4]!=b'RIFF' or data[8:12]!=b'WEBP' or uint(data,4,4)!=len(data)-8:fail('bounded exact RIFF WEBP required')
    top=list(chunks(data,12,len(data)))
    if not top or top[0].tag!=b'VP8X' or top[0].end-top[0].start!=10:fail('extended animation header')
    a=top[0].start;flags=data[a]
    if not flags&2 or flags&0xc1 or data[a+1:a+4]!=b'\0\0\0':fail('animation or reserved flags')
    w=uint(data,a+4,3)+1;h=uint(data,a+7,3)+1
    if not 1<=w<=MAX_DIM or not 1<=h<=MAX_DIM:fail('bounded canvas')
    anim=False;closed=False;seen=set();frames=[];has_alpha=False
    for c in top[1:]:
        a,b=c.start,c.end;tag=c.tag
        if tag in (b'ICCP',b'EXIF',b'XMP '):
            if tag in seen or b==a:fail('duplicate/empty metadata')
            if tag==b'ICCP' and (anim or frames):fail('ICC order')
            if tag!=b'ICCP':
                if not frames:fail('metadata order')
                closed=True
                if tag==b'EXIF' and b'XMP ' in seen:fail('EXIF order')
            seen.add(tag);continue
        if tag==b'ANIM':
            if anim or frames or closed or b-a!=6:fail('ANIM order/size')
            anim=True;continue
        if tag!=b'ANMF' or not anim or closed or b-a<24 or len(frames)>=MAX_FRAMES:fail('unsupported or misplaced frame chunk')
        x,y=2*uint(data,a,3),2*uint(data,a+3,3)
        fw,fh=1+uint(data,a+6,3),1+uint(data,a+9,3)
        dur=uint(data,a+12,3)
        if x+fw>w or y+fh>h or data[a+15]&0xfc or dur<=10:fail('invalid frame rectangle/flags/duration')
        sub=list(chunks(data,a+16,b))
        tags=[s.tag for s in sub]
        if tags not in ([b'VP8 '],[b'VP8L'],[b'ALPH',b'VP8 ']):fail('unsupported frame subchunk inventory')
        aw,ah,alpha=bitstream_dimensions(data,sub[-1])
        if (aw,ah)!=(fw,fh):fail('frame bitstream/header extent mismatch')
        if tags[0]==b'ALPH':
            ac=sub[0]
            if ac.end-ac.start<2:fail('alpha header')
            header=data[ac.start]
            if header&0xc0 or header&3 not in (0,1) or (header>>4)&3 not in (0,1):fail('unsupported alpha flags')
            if header&3==0 and ac.end-ac.start!=1+fw*fh:fail('raw alpha size')
            alpha=True
        has_alpha|=alpha
        # Include rect, blend/dispose flags, and all image subchunks, excluding
        # the duration field only. Identical slots are allowed but must be admitted.
        payload=digest(data[a:a+12]+data[a+15:b])
        frames.append(Frame(a+12,dur,payload,(x,y,fw,fh)))
    if not anim or not frames:fail('missing animation frames')
    for tag,flag in ((b'ICCP',0x20),(b'EXIF',8),(b'XMP ',4)):
        if bool(flags&flag)!=(tag in seen):fail('metadata flag mismatch')
    if bool(flags&0x10)!=has_alpha:fail('alpha flag mismatch (conservative supported subset)')
    return {'width':w,'height':h,'frames':tuple(frames),'duration_ms':sum(f.duration_ms for f in frames),'container_checked_only':True,'bitstream_decoded':False}

def _clock(n,num,den):
    if type(n) is not int or not 1<=n<=MAX_FRAMES or type(num) is not int or type(den) is not int or not 1<=num<=120000 or not 1<=den<=10000:fail('slot clock bound')
    fps=Fraction(num,den)
    if not 1<=fps<=60:fail('supported frame rate 1..60')
    ideal=Fraction(1000,1)/fps
    boundaries=[nearest(i*ideal)for i in range(n+1)]
    durations=[b-a for a,b in zip(boundaries,boundaries[1:])]
    if any(not 10<x<=MAX_DURATION for x in durations):fail('unsupported millisecond duration')
    errors=[abs(Fraction(b)-i*ideal)for i,b in enumerate(boundaries)]
    if max(errors)>Fraction(1,2):fail('absolute boundary drift')
    return ideal,boundaries,durations,max(errors)

def plan_retime(data,*,fps_num,fps_den,expected_slot_hashes):
    """Return *new bytes* and plan receipt, never mutate input.
    
    expected_slot_hashes must be independently admitted ANMF hashes in source-slot
    order, from a trusted exporter/mapping receipt. Deriving from this same file
    cannot prove source-slot completeness. Count+hash equality is necessary, not
    proof of image decoding, source identity, or prior approval.
    """
    if type(expected_slot_hashes) not in (list,tuple) or not 1<=len(expected_slot_hashes)<=MAX_FRAMES or not all(valid_digest(x) for x in expected_slot_hashes):fail('expected slot identity inventory')
    q=inspect(data);frames=q['frames']
    if len(frames)!=len(expected_slot_hashes):fail('missing/merged/additional slot')
    if tuple(f.payload_sha256 for f in frames)!=tuple(expected_slot_hashes):fail('slot order/payload mismatch')
    ideal,boundaries,durations,error=_clock(len(frames),fps_num,fps_den)
    lo=ideal.numerator//ideal.denominator;hi=-(-ideal.numerator//ideal.denominator)
    if any(not lo<=f.duration_ms<=hi for f in frames):fail('not a same-cadence rounding repair')
    out=bytearray(data);changed=[]
    for i,(f,d) in enumerate(zip(frames,durations)):
        if f.duration_ms!=d:
            out[f.duration_offset:f.duration_offset+3]=d.to_bytes(3,'little');changed.append(i)
    result=bytes(out);after=inspect(result)
    if len(result)!=len(data) or tuple(f.payload_sha256 for f in after['frames'])!=tuple(expected_slot_hashes) or [f.duration_ms for f in after['frames']]!=durations:fail('post-edit invariant')
    # Verify every unchanged range, even container headers and metadata.
    at=0
    for f in frames:
        p=f.duration_offset
        if data[at:p]!=result[at:p]:fail('non-duration byte mutation')
        at=p+3
    if data[at:]!=result[at:]:fail('non-duration tail mutation')
    receipt={'status':'TIMING_PLAN_CONTAINER_ONLY','source_sha256':digest(data),'candidate_sha256':digest(result),'slot_count':len(frames),'old_duration_ms':q['duration_ms'],'planned_duration_ms':boundaries[-1],'fps':{'num':fps_num,'den':fps_den},'exact_total_ms':str(ideal*len(frames)),'max_absolute_boundary_error_ms':str(error),'changed_slot_indices':changed,'all_non_duration_bytes_equal':True,'frame_payloads_equal':True,'source_slot_proof_independently_verified':False,'image_decode_verified':False,'production_ready':False,'applied_to_existing_artifact':False}
    return result,receipt

"""Trusted, fixed synthetic fixture media path. Not an arbitrary media executor."""
from pathlib import Path
from fractions import Fraction
import hashlib,json,subprocess,os

FF='/usr/bin/ffmpeg'; FP='/usr/bin/ffprobe'
PINS={FF:'51ed6e2755d9e0a99607670e0783784be02bde417c933e7fc41ec5693b450983',FP:'026397cbb06826b42acfaf121526b77b4b08645ef4dd394a43ac0d0b8233f5b1'}
W,H,FPS,N=320,180,15,1350

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def pins():
    for p,h in PINS.items():
        if not Path(p).is_file() or sha(p)!=h:raise ValueError('trusted binary identity mismatch; fixture execution HOLD')

def run(cmd):
    r=subprocess.run(cmd,check=True,capture_output=True,timeout=60,env={'PATH':os.defpath})
    if r.stderr.strip():raise ValueError('media tool reported error/warning; HOLD')
    return r.stdout

def _encode():return ['-an','-c:v','libx264','-preset','veryfast','-crf','0','-g','150','-bf','0','-threads','1','-pix_fmt','yuv420p','-movflags','+faststart']

def _in(p):
    p=Path(p)
    if not p.is_file() or p.is_symlink() or p.stat().st_size>2_000_000 or p.suffix!='.mp4':raise ValueError('invalid fixed fixture file')
    return ['-protocol_whitelist','file','-f','mov','-enable_drefs','0','-use_absolute_path','0','-i',str(p)]

def synth(path):
    # Original silent synthetic geometry, unique frame markers; no real footage.
    args=[FF,'-hide_banner','-loglevel','error','-nostdin','-n','-f','rawvideo','-pixel_format','yuv420p','-video_size',f'{W}x{H}','-framerate',str(FPS),'-i','pipe:0',*_encode(),str(path)]
    chroma=bytes([128])*(W*H//2)
    with subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,env={'PATH':os.defpath}) as proc:
        try:
            for i in range(N):
                frame=bytearray([40+20*(i//450)])*(W*H);x=20+(i%120);y=45+(i//30)%40
                for row in range(y,y+24):frame[row*W+x:row*W+x+44]=bytes([150])*44
                # Eleven-bit frame clock barcode, visible as abstract geometry.
                for j in range(11):
                    val=225 if i&(1<<j) else 70
                    for row in range(145,153):frame[row*W+20+j*10:row*W+28+j*10]=bytes([val])*8
                proc.stdin.write(frame);proc.stdin.write(chroma)
            proc.stdin.close();err=proc.stderr.read();rc=proc.wait(timeout=30)
            if rc or err.strip():raise ValueError('synthetic source encode failed')
        except BaseException:
            proc.kill();proc.wait();raise

def proxy(source,dest):run([FF,'-hide_banner','-loglevel','error','-nostdin','-n',*_in(source),'-vf','scale=160:90:flags=neighbor',*_encode(),str(dest)])

EDIT_CLOCK_OPTIONS=('-enc_time_base:v','1:15','-r','15','-fps_mode','cfr','-video_track_timescale','15360')

def edit_graph(shots):
    if len(shots)!=3:raise ValueError('fixed fixture shot count')
    for s in shots:
        if type(s['source_in']) is not int or type(s['source_out']) is not int or not 0<=s['source_in']<s['source_out']<=N:raise ValueError('fixed bounded source interval')
    # concat uses a microsecond timebase; enforce exact frame clock afterwards.
    return '[0:v]split=3[a0][a1][a2];'+''.join(f'[a{i}]trim=start_frame={s["source_in"]}:end_frame={s["source_out"]},setpts=PTS-STARTPTS[v{i}];' for i,s in enumerate(shots))+'[v0][v1][v2]concat=n=3:v=1:a=0,settb=expr=1/15,setpts=N[out]'

def edit(source,dest,shots):
    # Only the exact trusted synthetic plan is called here; no arbitrary graph strings.
    if len(shots)!=3:raise ValueError('fixed fixture shot count')
    graph=edit_graph(shots)
    run([FF,'-hide_banner','-loglevel','error','-nostdin','-n',*_in(source),'-filter_complex',graph,'-map','[out]',*_encode(),*EDIT_CLOCK_OPTIONS,str(dest)])

def frames(path,expected_size):
    raw=run([FP,'-v','error',*_in(path),'-show_entries','stream=codec_name,codec_type,width,height,avg_frame_rate,r_frame_rate,time_base,pix_fmt,duration_ts:frame=pts','-show_streams','-show_frames','-of','json']);j=json.loads(raw);s=j['streams']
    if len(s)!=1 or s[0]['codec_type']!='video' or s[0]['codec_name']!='h264' or s[0]['pix_fmt']!='yuv420p' or [s[0]['width'],s[0]['height']]!=list(expected_size) or Fraction(s[0]['avg_frame_rate'])!=FPS or Fraction(s[0]['r_frame_rate'])!=FPS:raise ValueError('unexpected stream')
    tb=Fraction(s[0]['time_base']); pts=[x['pts'] for x in j['frames']]
    if len(pts)!=N or any(Fraction(p)*tb!=Fraction(i,FPS) for i,p in enumerate(pts)) or Fraction(s[0]['duration_ts'])*tb!=Fraction(N,FPS):raise ValueError('frame clock or terminal duration mismatch')
    return {'frames':len(pts),'time_base':str(tb),'first_pts':pts[0],'last_pts':pts[-1],'width':s[0]['width'],'height':s[0]['height'],'audio_streams':0,'rate':s[0]['avg_frame_rate'],'duration_seconds_exact':str(Fraction(s[0]['duration_ts'])*tb),'pts_sha256':hashlib.sha256(json.dumps(pts,separators=(',',':')).encode()).hexdigest()}

def checksums(path,scaled=False):
    cmd=[FF,'-v','error','-nostdin',*_in(path),'-map','0:v:0']
    if scaled:cmd+=['-vf','scale=160:90:flags=neighbor']
    cmd+=['-fps_mode','passthrough','-f','framemd5','pipe:1'];rows=[]
    for line in run(cmd).decode('ascii').splitlines():
        if not line.startswith('#') and line.strip():rows.append(line.split(',')[-1].strip())
    if len(rows)!=N:raise ValueError('decoded hash count')
    return rows

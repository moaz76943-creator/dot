"""Fixed admitted synthetic 90-second silent video + nonmusical impulse test."""
from pathlib import Path
from fractions import Fraction
import array, hashlib,json,os,shutil,struct,subprocess,sys,time
from audio_clock import clock_plan,split_pcm,assemble_pcm,chapter_metadata
import media

SOURCE_SHA='29ed0846ed5223baf19a8d9ae1ed34666ef39bac9f2fdac602ad4aa7abfed5ff'
BUDGET=500_000; RESERVE=55*1024*1024

def _sha(b):return hashlib.sha256(b).hexdigest()

def _free(root,extra):
    if shutil.disk_usage(root).free<RESERVE+extra:raise ValueError('disk reserve HOLD')

def synthetic_pcm(plan):
    if plan['total_samples']!=4320000 or plan['sample_rate']!=48000 or plan['channels']!=1:raise ValueError('fixed 90s impulse fixture only')
    b=bytearray(plan['total_samples']*2);positions=[r['start']['sample'] for r in plan['chapters']]+[plan['total_samples']-1]
    for i,s in enumerate(positions):struct.pack_into('<h',b,s*2,12000 if i%2==0 else -12000)
    return bytes(b),positions

def run_audio_fixture(root,episode):
    root=Path(root);source=root/'audio-admitted'/'restored.mp4';media.pins();_free(root,BUDGET)
    if not source.is_file() or source.is_symlink() or media.sha(source)!=SOURCE_SHA:raise ValueError('admitted synthetic identity mismatch')
    src_clock=media.frames(source,(320,180));src_hash=media.checksums(source);p=clock_plan({'schema':'long-audio-clock-v1','episode':episode,'sample_rate':48000,'channels':1});pcm,impulses=synthetic_pcm(p);parts=split_pcm(pcm,p);h=hashlib.sha256()
    for b in assemble_pcm(parts,p):h.update(b)
    if h.hexdigest()!=_sha(pcm):raise ValueError('PCM assembly drift')
    out=root/'audio-proof';out.mkdir(mode=0o700);meta=out/'chapters.ffmeta';meta.write_text(chapter_metadata(p),encoding='ascii');dest=out/'synthetic-audio-mux.mp4'
    args=[media.FF,'-hide_banner','-loglevel','error','-nostdin','-n',*media._in(source),'-f','s16le','-ar','48000','-ac','1','-i','pipe:0','-f','ffmetadata','-i',str(meta),'-map','0:v:0','-map','1:a:0','-map_chapters','2','-c:v','copy','-c:a','aac','-b:a','96k','-threads','1','-video_track_timescale','15360','-movflags','+faststart',str(dest)]
    t=time.monotonic()
    with subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,env={'PATH':os.defpath}) as proc:
        try:
            for chunk in assemble_pcm(parts,p):
                for start in range(0,len(chunk),65536):proc.stdin.write(chunk[start:start+65536])
            proc.stdin.close();err=proc.stderr.read();rc=proc.wait(timeout=30)
            if rc or err.strip():raise ValueError('single AAC encode/mux HOLD')
        except BaseException:proc.kill();proc.wait();raise
    elapsed=time.monotonic()-t
    if dest.stat().st_size>BUDGET or meta.stat().st_size+dest.stat().st_size>BUDGET:raise ValueError('audio fixture media cap')
    _free(root,0)
    # Independently verify decoded video order and actual stream/frame clock.
    video=media.checksums(dest)
    if video!=src_hash:raise ValueError('video stream-copy decoded identity mismatch')
    j=json.loads(media.run([media.FP,'-v','error',*media._in(dest),'-show_streams','-show_chapters','-of','json']));v=[s for s in j['streams'] if s['codec_type']=='video'];a=[s for s in j['streams'] if s['codec_type']=='audio'];other=[s['codec_type'] for s in j['streams'] if s['codec_type'] not in ('video','audio')]
    if len(v)!=1 or len(a)!=1 or any(k!='data' for k in other):raise ValueError('unexpected mux streams')
    v=v[0];a=a[0];f=json.loads(media.run([media.FP,'-v','error',*media._in(dest),'-select_streams','v:0','-show_entries','frame=pts','-show_frames','-of','json']));pts=[x['pts'] for x in f['frames']];tb=Fraction(v['time_base'])
    if [v['width'],v['height']]!=[320,180] or Fraction(v['avg_frame_rate'])!=15 or Fraction(v['duration_ts'])*tb!=90 or len(pts)!=1350 or any(Fraction(x)*tb!=Fraction(i,15) for i,x in enumerate(pts)):raise ValueError('actual video clock mismatch')
    if a['codec_name']!='aac' or int(a['sample_rate'])!=48000 or a['channels']!=1:raise ValueError('unexpected audio stream')
    atb=Fraction(a['time_base']);audio_samples=Fraction(a['duration_ts'])*atb*48000
    if audio_samples!=p['total_samples']:raise ValueError('audio track duration mismatch')
    chapters=[]
    if len(j.get('chapters',[]))!=len(p['chapters']):raise ValueError('chapter metadata count')
    for actual,expected in zip(j['chapters'],p['chapters']):
        ctb=Fraction(actual['time_base']);start=Fraction(actual['start'])*ctb*48000;end=Fraction(actual['end'])*ctb*48000
        if start!=expected['start']['sample'] or end!=expected['end']['sample'] or actual.get('tags',{}).get('title')!=expected['id']:raise ValueError('chapter actual clock mismatch')
        chapters.append({'id':expected['id'],'start_sample':int(start),'end_sample':int(end),'track_time_base':actual['time_base']})
    packets=json.loads(media.run([media.FP,'-v','error',*media._in(dest),'-select_streams','a:0','-show_packets','-show_entries','packet=pts,dts,duration,side_data_list','-of','json']))['packets']
    if not packets or any(p0['dts']!=p0['pts'] or p0['duration']<=0 for p0 in packets) or any(x['pts']+x['duration']!=y['pts'] for x,y in zip(packets,packets[1:])):raise ValueError('audio packets discontinuous')
    packet_start=Fraction(packets[0]['pts'])*atb*48000;packet_end=Fraction(packets[-1]['pts']+packets[-1]['duration'])*atb*48000
    if packet_end!=p['total_samples'] or packet_start>0:raise ValueError('AAC packet terminal mismatch')
    raw=media.run([media.FF,'-v','error','-nostdin',*media._in(dest),'-map','0:a:0','-f','s16le','-acodec','pcm_s16le','pipe:1']);pcm_dec=array.array('h');pcm_dec.frombytes(raw)
    if sys.byteorder!='little':pcm_dec.byteswap()
    peaks=[]
    for pos in impulses:
        lo=max(0,pos-2048);hi=min(len(pcm_dec),pos+2049)
        if lo>=hi:raise ValueError('impulse window outside decoded audio')
        loc=max(range(lo,hi),key=lambda i:abs(pcm_dec[i]));peaks.append({'source_sample':pos,'decoded_peak_sample':loc,'offset_samples':loc-pos,'peak_abs':abs(pcm_dec[loc])})
    if any(x['peak_abs']==0 for x in peaks):raise ValueError('synthetic impulse missing')
    media.pins()
    if media.sha(source)!=SOURCE_SHA:raise ValueError('admitted source changed')
    r={'status':'SYNTHETIC_90S_PCM_CHAPTER_AAC_MUX_VERIFIED','admitted_restored_video_sha256':SOURCE_SHA,'output_sha256':media.sha(dest),'output_bytes':dest.stat().st_size,'external_mux_seconds':round(elapsed,4),'pcm_original_assembled_sha256':_sha(pcm),'pcm_samples':p['total_samples'],'single_aac_encode':True,'video_decoded_equal_frames':len(video),'video_pts_sha256':_sha(json.dumps(pts,separators=(',',':')).encode()),'video_exact_duration_seconds':90,'audio_track_samples':int(audio_samples),'audio_time_base':a['time_base'],'audio_packets':len(packets),'packet_first_pts_samples':int(packet_start),'packet_end_samples':int(packet_end),'first_packet_side_data':packets[0].get('side_data_list',[]),'last_packet_duration':packets[-1]['duration'],'decoded_pcm_samples':len(pcm_dec),'aac_padding_difference_samples':len(pcm_dec)-p['total_samples'],'impulse_neighborhood_peaks':peaks,'chapters':chapters,'audio_codec_lossy_not_pcm_identical':True,'production_ready':False,'real_narration_qualified':False,'published':False}
    (out/'proof.json').write_text(json.dumps(r,indent=2)+'\n');return r

"""Fixed admitted synthetic sidecar verification, no video re-encode or real narration."""
from pathlib import Path
from fractions import Fraction
from editorial import editorial_plan,resume_sidecars
import json,hashlib,tempfile,shutil,os
import media
ADMITTED_SHA='b12e162637331376f373c774bcc16f742a63f1c0e1bc15b929f77ff0b9c9c726'
RESTORED_SHA='29ed0846ed5223baf19a8d9ae1ed34666ef39bac9f2fdac602ad4aa7abfed5ff'
PTS_SHA='bd2d731e88271567da79d0c2891aa204703afa0f55608570d6bce0cac948571b'

def fixture(root):
    root=Path(root)
    if shutil.disk_usage(root).free<55*1024*1024+65536:raise ValueError('disk reserve HOLD')
    source=root/'editorial-admitted'/'synthetic-audio-mux.mp4'
    if not source.is_file() or source.is_symlink() or source.stat().st_size!=203651 or media.sha(source)!=ADMITTED_SHA:raise ValueError('admitted synthetic source identity mismatch')
    raw=(root/'example-editorial.json').read_bytes();p,c=editorial_plan(raw)
    if p['frames']!=1350 or p['sample_rate']!=48000 or p['total_samples']!=4320000 or not p['cues'] or any(x['kind']!='synthetic_label' for x in p['cues']):raise ValueError('fixed fixture contract')
    media.pins()
    observed=json.loads(media.run([media.FP,'-v','error',*media._in(source),'-show_streams','-show_chapters','-of','json']))
    v=[s for s in observed['streams'] if s['codec_type']=='video'];a=[s for s in observed['streams'] if s['codec_type']=='audio']
    if len(v)!=1 or len(a)!=1 or [v[0]['width'],v[0]['height']]!=[320,180] or Fraction(v[0]['avg_frame_rate'])!=15 or Fraction(v[0]['duration_ts'])*Fraction(v[0]['time_base'])!=90 or Fraction(a[0]['duration_ts'])*Fraction(a[0]['time_base'])*48000!=4320000:raise ValueError('actual media clocks mismatch')
    j=json.loads(media.run([media.FP,'-v','error',*media._in(source),'-select_streams','v:0','-show_entries','frame=pts','-show_frames','-of','json']))
    pts=[x['pts'] for x in j['frames']];tb=Fraction(v[0]['time_base']);ph=hashlib.sha256(json.dumps(pts,separators=(',',':')).encode()).hexdigest()
    if len(pts)!=1350 or ph!=PTS_SHA or any(Fraction(x)*tb!=Fraction(i,15)for i,x in enumerate(pts)):raise ValueError('actual frame clock mismatch')
    if len(observed['chapters'])!=len(p['chapters']):raise ValueError('actual chapter count')
    for a0,b in zip(observed['chapters'],p['chapters']):
        t=Fraction(a0['time_base'])*48000
        if a0['start']*t!=b['start_sample'] or a0['end']*t!=b['end_sample'] or a0.get('tags',{}).get('title')!=b['id']:raise ValueError('actual chapter metadata mismatch')
    scratch=tempfile.TemporaryDirectory()
    try:
        first=resume_sidecars(scratch,raw);again=resume_sidecars(scratch,raw)
        if first['state']!='CREATED' or again['state']!='REUSED_EXACT':raise ValueError('sidecar restart mismatch')
        srtpath=Path(scratch.name)/first['manifest_sha256']/'captions.srt'
        packets=json.loads(media.run([media.FP,'-v','error','-protocol_whitelist','file','-f','srt','-i',str(srtpath),'-show_streams','-show_packets','-of','json']))
        if len(packets['streams'])!=1 or packets['streams'][0]['codec_name']!='subrip':raise ValueError('sidecar codec')
        st=Fraction(packets['streams'][0]['time_base']);actual=[]
        if len(packets['packets'])!=len(p['cues']):raise ValueError('sidecar cue count')
        for a0,b in zip(packets['packets'],p['cues']):
            start=Fraction(a0['pts'])*st;end=Fraction(a0['pts']+a0['duration'])*st
            expected=(b['start_sample']*1000//48000,b['end_sample']*1000//48000)
            if (start*1000,end*1000)!=expected or not 0<=start<end<=90:raise ValueError('sidecar packet timing mismatch')
            actual.append({'id':b['id'],'start_ms':expected[0],'end_ms':expected[1]})
        out=root/'editorial-proof';out.mkdir(mode=0o700)
        for name in ('manifest.json','plan.json','captions.srt'):
            b=(srtpath.parent/name).read_bytes()
            with (out/name).open('xb') as f:f.write(b)
        if media.sha(source)!=ADMITTED_SHA:raise ValueError('source mutation')
        result={'status':'SYNTHETIC_EXISTING_90S_EDITORIAL_SIDECAR_VERIFIED','source_sha256':ADMITTED_SHA,'source_unchanged':True,'video_exact_frames':len(pts),'video_pts_sha256':ph,'video_duration_seconds':90,'actual_audio_duration_samples':4320000,'sample_rate':48000,'actual_chapters':p['chapters'],'actual_subrip_packets':actual,'atomic_manifest_resume_exact':True,'artifacts':first['artifacts'],'new_video_rendered':False,'new_media_bytes':0,'narration_alignment_verified':False,'actual_caption_pixels_verified':False,'production_ready':False,'published':False}
        (out/'proof.json').write_text(json.dumps(result,indent=2)+'\n')
        return result
    finally:scratch.cleanup()

from pathlib import Path
import subprocess as s,hashlib,json,zipfile,re,tempfile,importlib.metadata as md,numpy as np
P=Path('proof')
def sha(b): return hashlib.sha256(b).hexdigest()
def run(*a):return s.check_output(a)
def audio(f):
 log=s.run(['ffmpeg','-hide_banner','-i',str(f),'-vn','-af','silencedetect=n=-42dB:d=0.05,loudnorm=I=-14:TP=-1.5:print_format=json','-f','null','-'],stderr=s.PIPE,check=True).stderr.decode()
 v=json.JSONDecoder().raw_decode(log[log.rindex('{'):])[0]
 i,t=map(float,[v['input_i'],v['input_tp']]);d=max(map(float,re.findall('silence_duration: ([0-9.]+)',log)),default=0)
 return dict(I=i,TP=t,silence=d,levels=abs(i+14)<=.5 and t<=-1 and d<=.45)
def version(p):
 try:return md.version(p)
 except md.PackageNotFoundError:return 'MISSING'
if __name__=='__main__':
 b=Path('../inputb');z=zipfile.ZipFile(next(b.glob('*source.zip')))
 def get(end):return z.read(next(x for x in z.namelist() if x.endswith('/'+end)))
 v=get('voice-v2.wav');assert sha(v)==json.loads(get('voice-v2.receipt.json'))['raw_audio_sha256']
 out={'archived_ASR':json.loads(get('decoded-asr.json'))['result'],'local':{p:version(p) for p in ['onnxruntime','faster-whisper','numpy','playwright']}}
 for stage in ('raw','mux','mobile','verify'):
  r=json.loads(get(stage+'.stage.json'))['recipe'];out[stage]=[list(r['files']),r['runtime']]
 with tempfile.TemporaryDirectory() as tmp:
  f=Path(tmp)/'voice.wav';f.write_bytes(v)
  out['voice']=audio(f)
  for x in [*b.glob('*.mp4'),*Path('../inputa').glob('*039*mp4')]:
   m=json.loads(run('ffprobe','-v','error','-show_entries','stream=codec_name,width,height,nb_frames,avg_frame_rate,duration','-of','json',x))['streams']
   out[x.name]=[sha(x.read_bytes()),m,audio(x) if len(m)>1 else None]
  assert out['Dot-Oven-034-master.mp4'][0] in get('verify.stage.json').decode()
  run('ffmpeg','-v','error','-i',f,'-t','3','proof/voice.wav','-y')
  def frames(x):return np.frombuffer(run('ffmpeg','-v','error','-i',x,'-vf','scale=180:320','-pix_fmt','gray','-f','rawvideo','-'),np.uint8).reshape(-1,320,180)
  xs=sorted(Path('../inputa').glob('*039*master*.mp4'));a,c=map(frames,xs)
  diff=np.abs(a.astype(float)-c).mean((1,2));n=int(diff.argmax());out['washer']=[n,diff[n],int((diff>1).sum())]
  for j,x in enumerate(xs):run('ffmpeg','-v','error','-ss',str(n/30),'-i',x,'-frames:v','1','-vf','scale=360:640','-y',P/f'w{j}.png')
 (P/'media.json').write_text(json.dumps(out,indent=2))

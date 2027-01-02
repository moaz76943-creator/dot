from audit import *
import sys
if not __debug__:raise RuntimeError('checks required')
z=zipfile.ZipFile('../inputb/Dot-Oven-034-source.zip');k=zipfile.ZipFile('../inputa/Muse-Dot-Repair-Kit.zip')
def get(end):return z.read(next(x for x in z.namelist() if x.endswith('/'+end)))
def vendor(name):return k.read('Muse-Dot/starter/engine_snapshot/'+name)
files=json.loads(get('verify.stage.json'))['recipe']['files']
with tempfile.TemporaryDirectory() as temp:
 d=Path(temp)
 def stage(name,b):
  p=d/name;p.parent.mkdir(exist_ok=True,parents=True);p.write_bytes(b)
 for name in ['engine/audio_builder.py','engine/batch.py','studio.py','qa/relevance_hook_gate.py','qa/visual_story_guard.py']:
  assert sha(vendor(name))==files[name]
  stage(name,vendor(name))
 stage('config/owner_rules.json',vendor('config/owner_rules.json'))
 cues=json.loads(get('foley-v1.json'));cue,=cues
 assert sha(vendor(cue['path']))==cue['sha256']=='49e7ca88743fca974bb8676ea138b751cfd8f9033b5e7af8736c2a215d6edbc1'
 stage(cue['path'],vendor(cue['path']))
 assert sha(get('voice-v2.wav'))=='462c379f17b4c6884ae1882ed81df6a76988221f25f176f53132179bd6852e88'
 stage('voice.wav',get('voice-v2.wav'));stage('fx.json',get('foley-v1.json'))
 cmd=[sys.executable,'engine/audio_builder.py','--voice','voice.wav','--cues','fx.json','--work','work','--out','out.wav']
 result=json.loads(s.check_output(cmd,cwd=d))
 result['archived_equal']=sha(get('voice-final-v2.wav'))==result['sha256']
 stage('ref.wav',get('voice-final-v2.wav'))
 def pcm(path):
  return np.frombuffer(run('ffmpeg','-v','error','-i',path,'-ar','8000','-ac','1','-f','f32le','-'),np.float32).astype(float)
 old=pcm(d/'ref.wav');fresh=pcm(d/'out.wav')
 result['offset_windows']=[]
 for t in [0.2,3,6,9,10.82,12,15,17.56,20,23,25]:
  i=round(t*8000);start=max(0,i-4800);a=old[i:i+3200];b=fresh[start:i+8000]
  corr=np.correlate(b,a,'valid')/np.sqrt(np.maximum(1e-12,np.convolve(b*b,np.ones(len(a)),'valid')*np.dot(a,a)))
  result['offset_windows'].append([t,round((start+int(corr.argmax())-i)/8,2),round(float(corr.max()),4)])
 import wave
 def samples(f):
  with wave.open(str(f)) as w:
   assert w.getframerate()==48000 and w.getnchannels()==2 and w.getsampwidth()==2
   return np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2)
 a=samples(d/'ref.wav');b=samples(d/'out.wav');offset=len(b)-len(a)
 result['sample_offset']=offset;result['suffix_exact']=bool(np.array_equal(a,b[offset:]))
 result['lead_peak_counts']=int(np.max(np.abs(b[:offset].astype(float))))
 result['lead_ms']=round(offset/48,3)
 result['archived_window_check']={x:json.loads(get('asr-'+x+'-window.json'))[0] for x in ['use','follow']}
 result['fx']=cue;result['wav']=audio(d/'out.wav')
 run('ffmpeg','-v','error','-i',d/'out.wav','-c:a','aac','-b:a','192k',d/'out.m4a')
 result['aac']=audio(d/'out.m4a')
 run('ffmpeg','-v','error','-i',d/'out.m4a','-t','3','-y',P/'mix.wav')
 cue['license']='NC';stage('fx.json',json.dumps(cues).encode())
 p=s.run(cmd,cwd=d,capture_output=True)
 assert p.returncode and b'Foley rights' in p.stderr
 result['invalid_license']='rejected'
 (P/'mix.json').write_text(json.dumps(result,indent=2));print(result['archived_equal'],result['wav'],result['aac'])

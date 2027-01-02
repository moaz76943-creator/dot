from audit import *
import sys,shutil,time,resource
if not __debug__:raise RuntimeError('checks required')
z=zipfile.ZipFile('../inputb/Dot-Oven-034-source.zip')
k=zipfile.ZipFile('../inputa/Muse-Dot-Repair-Kit.zip')
r=json.loads(z.read('evidence/final/mux.stage.json'))
recipe=r['recipe']; runtime=recipe['runtime']
print(runtime.keys(),recipe['files'].keys())
def check(data,h):
 if sha(data)!=h:raise ValueError(h)
 return data
for name,h in [('engine/mux_clock.py','9c05f1d871d7ef55f5e9acd5c28aaf673b20eb02448ac3ec2afff36a36ee15e2'),('engine/segment_repair.py','22df925aff8410aa1c5ca5af398f90e6a79402feb84c8ca7449b90a14e98bb3d')]:
 check(k.read('Muse-Dot/starter/engine_snapshot/'+name),h)
with tempfile.TemporaryDirectory() as d:
 d=Path(d)
 for name,h in recipe['files'].items():
  data=check(k.read('Muse-Dot/starter/engine_snapshot/'+name),h)
  if name.startswith('engine/') or name.startswith('assets/'):
   f=d/name;f.parent.mkdir(exist_ok=True,parents=True);f.write_bytes(data)
 for name,h in r['input_sha256'].items():
  end=Path(name).name
  data=Path('../inputb/Dot-Oven-034-raw.mp4').read_bytes() if end.endswith('.mp4') else z.read(next(x for x in z.namelist() if x.endswith('/'+end)))
  (d/end).write_bytes(check(data,h))
 for name in ['ffmpeg','ffprobe']:
  assert sha(Path(shutil.which(name)).read_bytes()) in json.dumps(runtime)
 start=time.monotonic()
 p=s.run([sys.executable,'-m','engine.mux_clock','visual-master-v3.mp4','voice-final-v2-padded.wav','out.mp4','--ass','captions-v2.ass','--fonts','assets/fonts'],cwd=d,check=True,capture_output=True)
 result=json.loads(p.stdout);result.update(seconds=time.monotonic()-start,rss_kb=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,sha=sha((d/'out.mp4').read_bytes()),files=recipe['files'])
 result['identical']=result['sha']==sha(Path('../inputb/Dot-Oven-034-master.mp4').read_bytes())=='271eb69ba7ec3616419f037aa025fb138d62ff663ecd9b38b13d41d6a7ecd376'
 print(result);(P/'mux.json').write_text(json.dumps(result,indent=2));assert result['identical']

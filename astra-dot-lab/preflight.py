from audit import *
import shutil,platform
from jobs import digest
z=zipfile.ZipFile('../inputb/Dot-Oven-034-source.zip')
k=zipfile.ZipFile('../inputa/Muse-Dot-Repair-Kit.zip')
stages={}
for step in ['raw','mux','mobile','verify']:
 spec=json.loads(z.read(f'evidence/final/{step}.stage.json'))['recipe'];r=spec['runtime']
 a={}
 for f,h in spec['files'].items():
  p='Muse-Dot/starter/engine_snapshot/'+f
  a[f]=sha(k.read(p))==h if p in k.namelist() else None
 stages[step]=dict(files=a,python=[platform.python_version(),r['python']],packages={p:[version(p),v] for p,v in r['packages'].items()},executables={n:digest(shutil.which(n))==v['sha256'] for n,v in r['executables'].items()})
rules=json.loads(k.read('Muse-Dot/starter/engine_snapshot/config/owner_rules.json'))
out=dict(stages=stages,owner={n:rules[n] for n in ['duration_seconds','caption_safe_x','caption_safe_y','caption_font_size','min_measured_oss_tools','silence_threshold_db']},chromium_backend=Path('/usr/lib/chromium/chromium').is_file(),release='HOLD')
(P/'preflight.json').write_text(json.dumps(out,indent=2));print(out['stages']['verify'])

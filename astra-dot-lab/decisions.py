"""Advisory routing only. This laboratory has no release authority."""
from jobs import require,digest
from pathlib import Path
import json
def route(candidate,expected,root):
 missing=[];changed=[]
 for name,sha in expected.items():
  p=root/name
  if not p.is_file() or p.is_symlink() or not p.resolve().is_relative_to(root.resolve()):missing.append(name)
  elif digest(p)!=sha:changed.append(name)
 if missing or changed:return dict(state='HOLD_EVIDENCE',missing=missing,changed=changed)
 if candidate.get('sev0')!=0 or type(candidate.get('sev0'))!=int:return dict(state='HOLD_SAFETY')
 if not expected or any(candidate.get(k) is not True for k in ('rights','pretext','audio','hook','meaning','verify','native','provenance','independent_receipt')):return dict(state='HOLD_REVIEW')
 if type(candidate.get('vision')) not in (int,float) or not 85<=candidate['vision']<=100 or type(candidate.get('measured_tools'))!=int or candidate['measured_tools']<20:return dict(state='HOLD_OWNER_RULES')
 return dict(state='REFER_TO_DOT_AND_SALEEM')
def log():
 root=Path('.');rows=[]
 for name,decision,files in [
 ('oven','REVIEW_TIMING_ONLY',['phase2/endfix.json','phase2/oven-adaptive.json','phase2/caption-replay.json']),
 ('foil','REVIEW_VISUAL_ONLY',['phase2/Foil-Faces.mp4','phase2/foil-pair.json']),
 ('window','REVIEW_VISUAL_ONLY',['phase2/Window-ABC.mp4','phase2/pixels.json','phase2/captions.json']),
 ('cache','REVIEW_LOCAL_ONLY',['phase2/mobile.json','phase2/ten.json']),
 ('geometry','REVIEW_LAB_ONLY',['phase2/glb.json','phase2/lod.json']),
 ('runtime','HOLD',['proof/preflight.json'])]:
  hashes={n:digest(root/n) for n in files}
  rows.append(dict(subject=name,scope=decision,release=route({},hashes,root),files=hashes))
 Path('phase2/review.json').write_text(json.dumps(rows,indent=2))
if __name__=='__main__':log()

from preflight import *
import sys,time
if not __debug__:raise RuntimeError('checks required')
r=stages['mobile']
assert all(r['files'].values()) and all(r['executables'].values()) and len(set(r['python']))==1 and not r['packages']
with tempfile.TemporaryDirectory() as t:
 d=Path(t);m=Path('../inputb/Dot-Oven-034-master.mp4')
 assert digest(m)=='271eb69ba7ec3616419f037aa025fb138d62ff663ecd9b38b13d41d6a7ecd376'
 script=d/'mobile.py';script.write_bytes(k.read('Muse-Dot/starter/engine_snapshot/engine/mobile_review.py'))
 a=time.monotonic();info=json.loads(run(sys.executable,script,m,d/'mobile.mp4'));info['elapsed_s']=time.monotonic()-a
 info['identical']=digest(d/'mobile.mp4')==info['review_sha256']==digest('../inputb/Dot-Oven-034-mobile.mp4')
 info['audio']=audio(d/'mobile.mp4')
 print(info);(P/'mobile.json').write_text(json.dumps(info,indent=2));assert info['identical']

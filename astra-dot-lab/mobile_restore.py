from store import Store,digest,require
from audit import *
import time,shutil
def resolve(cache,master,mobile,receipt,recipe):
 require(sha(json.dumps(recipe,sort_keys=True).encode())=='baec7c4dd3fd6a622bdd86ac9ac6cf4dbb82480e3357aeb53cf6111429572649','recipe drift')
 require(receipt['source_sha256']=='271eb69ba7ec3616419f037aa025fb138d62ff663ecd9b38b13d41d6a7ecd376' and receipt['review_sha256']=='aba60da53a668913c61fd86833ed7e7678d7d027fe340ae13c1cb28ee295768c','untrusted pair')
 require(digest(master)==receipt['source_sha256'] and digest(mobile)==receipt['review_sha256'],'wrong fixture')
 key=sha(json.dumps([receipt,recipe],sort_keys=True).encode())
 def verify(p):
  require(digest(p)==receipt['review_sha256'],'bytes')
  return digest(p)
 return Store(cache).resolve(key,receipt['review_sha256'],lambda q:shutil.copyfile(mobile,q),verify)
if __name__=='__main__':
 master=Path('../inputb/Dot-Oven-034-master.mp4');m=Path('../inputb/Dot-Oven-034-mobile.mp4')
 z=zipfile.ZipFile('../inputb/Dot-Oven-034-source.zip')
 receipt=json.loads(z.read('evidence/final/mobile.receipt.json'));recipe=json.loads(z.read('evidence/final/mobile.stage.json'))['recipe']
 require(receipt['review_sha256']=='aba60da53a668913c61fd86833ed7e7678d7d027fe340ae13c1cb28ee295768c','unpinned')
 info={'recipe':recipe['sha256'],'sha':digest(m),'iterations':[]}
 with tempfile.TemporaryDirectory() as d:
  for i in range(6):
   t=time.monotonic();p,status=resolve(d,master,m,receipt,recipe)
   info['iterations'].append([status,time.monotonic()-t])
  require(status=='hit','not reused')
  run('ffmpeg','-v','error','-xerror','-i',p,'-f','null','-')
  info['audio']=audio(p)
  info['frames']=int(run('ffprobe','-v','error','-select_streams','v','-count_frames','-show_entries','stream=nb_read_frames','-of','csv=p=0',p))
  require(info['frames']==806 and info['audio']['levels'],'levels or frames')
  print(info);Path('phase2/mobile.json').write_text(json.dumps(info,indent=2))

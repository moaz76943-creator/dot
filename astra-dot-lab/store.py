"""Single trusted local coordinator. Worker outputs are copied, never linked into writable workspaces."""
from jobs import *
import os,tempfile,shutil,fcntl
from reuse import evidence
def identity(stage,parts):
 keys={'asset':{'source','license','revision'},'visual':{'assets','engine','shaders','camera','fps','span','seed','runtime','lights','resolution','encoder'},'audio':{'text','voice','model','runtime','foley','mix'},'mux':{'visual','audio','captions','fonts','encoder','runtime'}}
 require(set(parts)>=keys[stage] and all(parts[k] is not None for k in parts),'incomplete recipe')
 return hashlib.sha256(json.dumps([stage,parts],allow_nan=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
class Store:
 def __init__(self,base):
  self.base=Path(base);self.base.mkdir(exist_ok=True)
 def resolve(self,key,expected,producer,validator=evidence):
  require(len(key)==64 and set(key)<=set('0123456789abcdef'),'key')
  p=self.base/(key+'.mp4')
  with open(self.base/(key+'.lock'),'a') as lock:
   fcntl.flock(lock,fcntl.LOCK_EX)
   require(not p.is_symlink(),'link')
   if p.exists():
    require(validator(p)==expected,'corrupt hit')
    return p,'hit'
   with tempfile.TemporaryDirectory(dir=self.base) as d:
    q=Path(d)/'stage.mp4';producer(q)
    require(q.is_file() and not q.is_symlink() and q.stat().st_nlink==1 and validator(q)==expected,'invalid')
    q.chmod(0o444)
    with q.open('rb') as f:os.fsync(f.fileno())
    os.link(q,p)
    fd=os.open(self.base,os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)
   return p,'stored'

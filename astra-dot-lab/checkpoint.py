"""Run only in Astra lab. Packages committed, tested files only, without a remote."""
from pathlib import Path
import hashlib,subprocess as s,json,tempfile,zipfile,os,re,sys
def run(*args,cwd=None):
 return s.check_output(args,cwd=cwd,stderr=s.STDOUT,text=True).strip()
def check(x):
 if not x:raise ValueError('checkpoint refused')
def sha(b):return hashlib.sha256(b).hexdigest()
def extract_test(bundle,where,head):
 run('git','clone','-q','-b','astra/dot-phase2',bundle,where)
 check(run('git','rev-parse','HEAD',cwd=where)==head)
 return run(sys.executable,'-m','unittest','-v',cwd=where)
def pack(dest):
 dest=Path(dest).resolve()
 check(not dest.exists() and not run('git','status','--porcelain') and run('git','branch','--show-current')=='astra/dot-phase2')
 head=run('git','rev-parse','HEAD')
 paths=run('git','ls-files').splitlines()
 hashes={}
 for p in paths:
  check(not Path(p).is_symlink() and not re.search(r'(^|/)(\.env|secrets?|credentials)|\.(pem|key)$',p,re.I))
  b=Path(p).read_bytes()
  check(not re.search(rb'-----BEGIN [A-Z ]*PRIVATE KEY|gh[pousr]_[A-Za-z0-9]{30}|github_pat_[A-Za-z0-9_]{45}',b))
  hashes[p]=sha(b)
 with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
  d=Path(tmp);bundle=d/'lab.bundle';run('git','bundle','create',bundle,'astra/dot-phase2')
  tests=extract_test(bundle,d/'clean',head)
  check(not run('git','status','--porcelain',cwd=d/'clean'))
  for p,h in hashes.items():check(sha((d/'clean'/p).read_bytes())==h)
  state={'branch':'astra/dot-phase2','head':head,'parent':run('git','rev-parse','HEAD^'),'bundle_sha256':sha(bundle.read_bytes()),'tree':run('git','rev-parse','HEAD^{tree}'),'release':'HOLD','files':hashes}
  files={'lab.bundle':bundle.read_bytes(),'state.json':json.dumps(state,indent=2).encode(),'tests.log':tests.encode(),'history.txt':run('git','log','--format=%H %s','1433618..HEAD').encode()}
  for p in paths:
   if p in ('NEXT.md','PHASE2.md') or p.startswith('phase2/'): files[p]=Path(p).read_bytes()
  files['SHA256SUMS']=''.join(sha(b)+'  '+k+'\n' for k,b in files.items()).encode()
  out=d/'bundle.zip'
  with zipfile.ZipFile(out,'w',8) as z:
   for k,b in files.items():z.writestr(k,b)
  with zipfile.ZipFile(out) as z:
   check(z.testzip()==None and all(z.read(k)==b for k,b in files.items()))
  check(run('git','rev-parse','HEAD')==head and not run('git','status','--porcelain'))
  os.link(out,dest);print(head,sha(dest.read_bytes()),tests.splitlines()[-3:])
if __name__=='__main__':pack(sys.argv[1])

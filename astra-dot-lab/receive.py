"""Offline verification for an archive already selected by its owner. No code from it runs here."""
from pathlib import Path
import hashlib,json,zipfile,tempfile,subprocess as s,os,re
from jobs import require,digest
BASE='f96942dabe758447f21e6b8aca3ea61496474a53'
def verify(path,expected,parent=BASE):
 require(re.fullmatch('[a-f0-9]{40}',parent) and len(expected)==64,'trusted input')
 require(not path.is_symlink() and path.is_file() and path.stat().st_size<=128*1024**2,'archive')
 with path.open('rb') as fp, tempfile.TemporaryDirectory() as td:
  d=Path(td)
  require(hashlib.file_digest(fp,'sha256').hexdigest()==expected,'outer digest')
  fp.seek(0)
  with zipfile.ZipFile(fp) as z:
   files=z.namelist()
   require(0<len(files)<=512 and len(set(files))==len(files) and sum(i.file_size for i in z.infolist())<=256*1024**2,'size')
   listing=z.read('SHA256SUMS').decode().splitlines()
   manifest={line[66:]:line[:64] for line in listing}
   require(len(listing)==len(files)-1 and set(manifest)==set(files)-{'SHA256SUMS'},'inventory')
   for name,h in manifest.items():
    require(not Path(name).is_absolute() and '..' not in Path(name).parts and hashlib.sha256(z.read(name)).hexdigest()==h,'member')
   state=json.loads(z.read('state.json'));head=state['head']
   require(re.fullmatch('[0-9a-f]{40}',head) and state['release']=='HOLD' and state['branch']=='astra/dot-phase2' and state['bundle_sha256']==manifest['lab.bundle'],'state')
   b=d/'archive.bundle';b.write_bytes(z.read('lab.bundle'))
   repo=d/'audit.git'
   s.run(['git','clone','-q','--bare','--single-branch','--branch',state['branch'],b,repo],check=True)
   def git(*args):return s.check_output(['git','--git-dir',repo,*args])
   require(git('rev-parse','HEAD').decode().strip()==head and git('rev-parse','HEAD^{tree}').decode().strip()==state['tree'],'head')
   git('merge-base','--is-ancestor',parent,head)
   paths=set()
   for entry in git('ls-tree','-r','-z',head).split(b'\0'):
    if not entry:continue
    meta,filename=entry.split(b'\t',1);mode,kind,obj=meta.split()
    require(mode in (b'100644',b'100755') and kind==b'blob','nonregular')
    name=filename.decode();paths.add(name);h=hashlib.sha256(git('cat-file','blob',obj)).hexdigest()
    require(h==state['files'][name],'tree file')
    if name.startswith('phase2/') or name in ('NEXT.md','PHASE2.md'):require(manifest[name]==h,'external copy drift')
   require(paths==set(state['files']),'tree list')
  require(digest(path)==expected,'replaced during review')
  return head
if __name__=='__main__':
 import sys
 print(verify(Path(sys.argv[1]),sys.argv[2]))

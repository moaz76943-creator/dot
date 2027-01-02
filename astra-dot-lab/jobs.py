"""Single-host research queue. Only coordinator writes database. No release path."""
import tempfile,shutil,json,sqlite3,time,secrets,hashlib,subprocess,math
from pathlib import Path
def require(ok,why):
 if not ok:raise ValueError(why)
def digest(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
class Queue:
 def __init__(self,db):
  self.c=sqlite3.connect(db,timeout=5,isolation_level=None)
  self.c.execute('CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY,topic TEXT UNIQUE,state TEXT,spec TEXT,token TEXT,expires REAL,checkpoint TEXT)')
 def add(self,spec):
  require(all(spec.get(k) for k in ('job','topic','fixture','plan','inputs','worker','file','commit','branch','cpu','ram','seconds')),'spec')
  require(all(type(spec[k]) is int and spec[k]>0 for k in ('seconds','cpu','ram')),'budget')
  require(Path(spec['file']).name==spec['file'] and spec['file'].endswith('.mp4'),'path')
  self.c.execute("INSERT INTO jobs VALUES(?,?,'ready',?,NULL,0,NULL)",(spec['job'],spec['topic'],json.dumps(spec,sort_keys=True)))
 def take(self,job,cpu,ram,now=None):
  c=self.c;now=time.time() if now is None else now;c.execute('BEGIN IMMEDIATE')
  try:
   item=c.execute('SELECT spec,checkpoint FROM jobs WHERE id=? AND (state IN ("ready","retry") OR (state="busy" AND expires<=?))',(job,now)).fetchone()
   if not item:return
   spec=json.loads(item[0]);live=[json.loads(r[0]) for r in c.execute("SELECT spec FROM jobs WHERE state='busy' AND expires>?",(now,))]
   if any(sum(x[k] for x in live)+spec[k]>limit for k,limit in [('cpu',cpu),('ram',ram)]):return
   token=secrets.token_hex(16)
   c.execute("UPDATE jobs SET state='busy',token=?,expires=? WHERE id=?",(token,now+spec['seconds'],job))
   return dict(spec=spec,lease=token,resume=item[1])
  finally:c.commit()
 def transition(self,job,token,state,checkpoint):
  require(state in ('retry','hold'),'state')
  require(self.c.execute("UPDATE jobs SET state=?,checkpoint=?,token=NULL WHERE id=? AND token=? AND state='busy' AND expires>?",(state,checkpoint,job,token,time.time())).rowcount==1,'stale')
 def accept(self,ticket,receipt,root,reviewer,trusted):
  # The coordinator owns the database and trusted manifest. Never review a mutable worker file in place.
  spec=ticket['spec'];job=spec['job'];token=ticket['lease']
  row=self.c.execute("SELECT spec FROM jobs WHERE id=? AND token=? AND state='busy' AND expires>?",(job,token,time.time())).fetchone()
  require(row and json.loads(row[0])==spec,'stale or changed')
  with tempfile.TemporaryDirectory() as folder:
   for name in (spec['file'],'tools.json','source.json','qa.json'):
    p=Path(root)/name
    require(p.is_file() and not p.is_symlink(),'missing or link')
    shutil.copyfile(p,Path(folder)/name)
   state=review(ticket,receipt,folder,reviewer,trusted)
   require(self.c.execute("UPDATE jobs SET state=?,checkpoint=?,token=NULL WHERE id=? AND token=? AND state='busy' AND expires>?",(state,trusted['sha'],job,token,time.time())).rowcount==1,'stale at commit')
   return state
def review(ticket,receipt,root,reviewer,trusted):
 require(type(receipt)==dict and receipt.get('spec')==ticket['spec'] and receipt.get('lease')==ticket['lease'],'binding')
 spec=ticket['spec'];require(reviewer and reviewer!=spec['worker'],'reviewer')
 p=Path(root)/spec['file'];require(not p.is_symlink() and p.is_file(),'file')
 require(receipt.get('sha')==digest(p)==trusted['sha'],'sha')
 for k in ['source','tools','qa']:
  f=Path(root)/(k+'.json')
  require(f.is_file() and not f.is_symlink() and digest(f)==trusted[k]==receipt.get(k),'evidence')
  require(json.loads(f.read_text())==trusted[k+'_body'],'evidence contents')
 data=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_entries','stream=codec_name,width,height,avg_frame_rate,nb_read_frames','-of','json',p]))['streams']
 require(data==trusted['streams'] and receipt.get('streams')==data,'media')
 subprocess.run(['ffmpeg','-v','error','-xerror','-i',p,'-f','null','-'],check=True)
 return 'reviewed_lab'
def slots(cpu,ram,disk,measurements):
 good=[n for n,cores,rss,space,errors in measurements if cores<=cpu and rss<=ram and space<=disk and not errors]
 return max(good,default=0)

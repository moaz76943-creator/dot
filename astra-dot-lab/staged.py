"""Ten independent 1s extracts. No production writes. Unknown source means no trial."""
from audit import *
from jobs import digest,require
from pixel_review import washer
from time import monotonic
import csv,os
def validate(path,frames,width):
 meta=json.loads(run('ffprobe','-v','error','-count_frames','-show_entries','stream=width,height,r_frame_rate,nb_read_frames,codec_name','-of','json',path))['streams']
 require(meta==[dict(width=width,height=width*16//9,r_frame_rate='30/1',nb_read_frames=str(frames),codec_name='h264')],'spec')
 return digest(path)
def one(parent,src,start,width):
 key=sha(json.dumps([src.name,start,width,digest(__file__),digest('/usr/bin/ffmpeg'),digest(src)],sort_keys=True).encode())
 out=parent/(key+'.mp4');rec=parent/(key+'.json')
 if rec.exists():
  require(out.exists() and not out.is_symlink() and validate(out,30,width)==json.loads(rec.read_text())['sha'],'tampered')
  return 'hit',out
 with tempfile.TemporaryDirectory(dir=parent) as td:
  p=Path(td)/'shot.mp4'
  run('ffmpeg','-v','error','-ss',str(start),'-i',src,'-an','-frames:v','30','-vf',f'scale={width}:{width*16//9}','-c:v','libx264','-threads','3','-preset','fast','-crf','18','-pix_fmt','yuv420p',p)
  h=validate(p,30,width)
  if out.exists():require(digest(out)==h,'orphan mismatch')
  else:os.link(p,out)
  r=Path(td)/'r.json';r.write_text(json.dumps(dict(sha=h)));os.link(r,rec)
 return 'new',out
def trial():
 paths=sorted(Path('../inputb').glob('*.mp4'))
 paths=[p for p in paths if not any(s in p.name for s in ['mobile','raw'])]
 paths+=sorted(Path('../inputa').glob('*039*master*.mp4'))
 trusted=json.loads(Path('proof/media.json').read_text())
 require(len(paths)==6 and all(digest(p)==trusted[p.name][0] for p in paths),'input')
 # Eight reference shots and two near-identical control clips, cut at the title regression.
 plan=[(p,t) for p in paths[:4] for t in (0,10)]+[(p,5) for p in paths[4:]]
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);rows=[]
  for src,start in plan:
   t=monotonic();status,small=one(d,src,start,540);preview=monotonic()-t
   t=monotonic()
   if '039' in src.name:
    # Confirm contrast at the native 039 tag edge with a short decode, not a native encode.
    b=run('ffmpeg','-v','error','-ss',str(start),'-i',src,'-frames:v','30','-vf','crop=800:132:140:282','-pix_fmt','rgb24','-f','rawvideo','-')
    raw=np.frombuffer(b,dtype=np.uint8).reshape(30,132,800,3)
    reject=any(int((fr[25:32,20:780].min(2)>195).sum())>=24 for fr in raw)
   else:reject=False
   qc=monotonic()-t;t=monotonic()
   if not reject:one(d,src,start,1080)
   native=monotonic()-t if not reject else 0
   rows.append([src.name,start,preview,qc,native,int(reject),digest(small)])
  t=monotonic()
  for src,start in plan:require(one(d,src,start,540)[0]=='hit','duplicate')
  hit=monotonic()-t
  _,q=one(d,*plan[0],540);q.write_bytes(q.read_bytes()[:-480])
  try:one(d,*plan[0],540)
  except (ValueError,s.CalledProcessError):pass
  else:raise RuntimeError('tamper accepted')
  require(sum(r[5] for r in rows)==1 and rows[-2][5]==1,'controls')
  with open('phase2/ten.csv','w') as f:
   c=csv.writer(f);c.writerow(['input','start','preview_s','probe_s','native_s','rejected','preview_sha']);c.writerows(rows)
  info=dict(hits_s=hit,preview_p=np.percentile([r[2] for r in rows],[50,95]).tolist(),native_p=np.percentile([r[4] for r in rows if r[4]],[50,95]).tolist(),skipped=1,tamper_rejected=True)
  print(info);Path('phase2/ten.json').write_text(json.dumps(info,indent=2))
if __name__=='__main__':trial()

from audit import *
from jobs import require,digest
OUT=Path('phase2')
def intervals(ids):
 groups=[]
 for i in ids:
  if groups and i==groups[-1][1]+1:groups[-1][1]=i
  else:groups.append([i,i])
 return groups
def washer(path):
 # Regression fixture only. Top edge pinned to tag geometry of 039, font and background specific.
 p=s.Popen(['ffmpeg','-v','error','-xerror','-i',path,'-vf','crop=800:132:140:282','-pix_fmt','rgb24','-f','rawvideo','-'],stdout=s.PIPE)
 hits=[];n=0;bands=[]
 while True:
  buf=p.stdout.read(132*800*3)
  if not buf:break
  a=np.frombuffer(buf,np.uint8).reshape(132,800,3)
  edge=a[41:52,44:756].astype(float)
  tag=np.mean((edge[:,:,2]-edge[:,:,0]>18)&(edge[:,:,0]<75)&(edge[:,:,2]<115))>.8
  white=int((a[25:32,20:780].min(2)>195).sum())
  if tag and white>=24:hits.append(n)
  if n==202:bands=[bool(tag),white]
  n+=1
 require(p.wait()==0 and n>202,'decode');p.stdout.close()
 return dict(sha=digest(path),frames=n,alert_ranges=intervals(hits),frame202=bands,alerts=len(hits))
def window(path):
 p=s.Popen(['ffmpeg','-v','error','-xerror','-i',path,'-pix_fmt','rgb24','-f','rawvideo','-'],stdout=s.PIPE)
 masks=[];diff=[];ids=[];n=0;stills=[];prev=None
 while True:
  b=p.stdout.read(540*960*3)
  if not b:break
  a=np.frombuffer(b,np.uint8).reshape(960,540,3)
  small=a[::4,::4].astype(float)
  if prev is not None:diff.append(float(abs(small-prev).mean()))
  prev=small
  if n in [0,15,30,60,120,180,240,300,360,420,480,540,600,660,720,780]:stills.append(a)
  if n<60:
   r,g,blue=a.astype(float).transpose(2,0,1)
   mask=(g-r>40)&(g-blue>0)&(blue-r>20)
   points=[]
   for y in (0,480):
    iy,ix=np.nonzero(mask[y:y+480,:260])
    points.append([float(np.median(ix)),float(np.median(iy))] if len(ix)>100 else None)
   masks.append(points)
  n+=1
 require(n==842 and p.wait()==0,'window decode');p.stdout.close()
 sheet=np.vstack([np.hstack(stills[j:j+4]) for j in range(0,16,4)])
 s.run(['ffmpeg','-v','error','-y','-f','rawvideo','-s','2160x3840','-pixel_format','rgb24','-i','-','-vf','scale=864:1536','-frames:v','1',OUT/'window.jpg'],input=sheet.tobytes(),check=True)
 paired=[abs(x[1]-y[1]) for x,y in masks if x and y]
 return dict(sha=digest(path),frames=n,cloth_centres=masks,paired=len(paired),median_delta_y=float(np.median(paired)) if paired else None,delta_p50_2s=[round(float(np.median(diff[i:i+60])),3) for i in range(0,len(diff)-1,60)],audio=audio(path))
if __name__=='__main__':
 d={p.name:washer(p) for p in sorted(Path('../inputa').glob('*039*master*.mp4'))}
 print(d,flush=True)
 z=zipfile.ZipFile(next(Path('../inputc').glob('*.zip')))
 require(all(sha(z.read(x['path']))==x['sha256'] for x in json.loads(z.read('CHECKPOINT-REVIEW.json'))['files']),'checkpoint')
 d['window']=window(next(Path('../inputc').glob('*.mp4')))
 print({k:v for k,v in d['window'].items() if k!='cloth_centres'})
 (OUT/'pixels.json').write_text(json.dumps(d,indent=2))

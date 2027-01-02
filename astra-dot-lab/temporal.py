"""Reference-bound audit. Camera positions come from a trusted replay, never estimated from a worker report."""
from audit import *
from jobs import require
def inspect(movie,reference,offsets,box,min_drift=0.1):
 require(len(movie)==len(reference)==len(offsets)>2,'clock')
 x,y,w,h=box;require(x>=0 and y>=0 and w*h>100 and min(w,h)>0,'ROI')
 actual=[];expected=[]
 for a,b,(dx,dy) in zip(movie,reference,offsets):
  require(x+dx>=0 and y+dy>=0,'outside')
  r=a[y+dy:y+dy+h,x+dx:x+dx+w];q=b[y:y+h,x:x+w]
  require(r.shape==q.shape==(h,w),'clipping')
  actual.append(r);expected.append(q)
 a=np.array(actual,float);b=np.array(expected,float)
 velocity=np.abs(np.diff(a,axis=0)).mean((1,2))
 motion=np.abs(np.diff(b,axis=0)).mean((1,2))
 frozen=(velocity<min_drift)&(motion>min_drift*3)
 residual=np.abs(a-b).mean((1,2))
 # Adjacent ghost model, 50% opacity. Different offsets require additional references.
 ghost=np.abs(a[1:]-(b[1:]+b[:-1])*.5).mean((1,2))
 blend=(residual[1:]>.3)&(ghost<residual[1:]*.45)
 return dict(frozen=(np.flatnonzero(frozen)+1).tolist(),blend=(np.flatnonzero(blend)+1).tolist(),mismatch=np.flatnonzero(residual>.3).tolist(),global_min=float(np.abs(np.diff(movie.astype(float),axis=0)).mean((1,2)).min()))
def experiment():
 b=run('ffmpeg','-v','error','-i','phase2/Foil-Faces.mp4','-frames:v','60','-vf','scale=270:480','-pix_fmt','gray','-f','rawvideo','-')
 src=np.frombuffer(b,np.uint8).reshape(60,480,270)
 offsets=[(i,0) for i in range(60)]
 box=(66,210,135,145)
 cases={}
 for mode in ('normal','freeze','ghost','blackout'):
  a=np.zeros((60,480,330),np.uint8)
  for i,fr in enumerate(src):
   a[i,:,i:i+270]=fr
   if 18<=i<34:
    x,y,w,h=box;r=a[i,y:y+h,i+x:i+x+w]
    if mode=='freeze':r[:]=src[17,y:y+h,x:x+w]
    if mode=='ghost':r[:]=np.rint(.5*r+.5*src[i-1,y:y+h,x:x+w])
    if mode=='blackout':r[:]=0
  cases[mode]=inspect(a,src,offsets,box)
 return cases
if __name__=='__main__':
 d=experiment();print([(k,len(v['frozen']),len(v['blend']),len(v['mismatch']),v['global_min']) for k,v in d.items()])
 Path('phase2/temporal.json').write_text(json.dumps(d,indent=2))

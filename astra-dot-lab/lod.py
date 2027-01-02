"""Orthographic cylinder side/profile control for instancing, projected units in pixels."""
import numpy as np,math,json,time
from pathlib import Path
from jobs import require
from shells import orient
def choose(radius,tolerance=.75):
 require(0<radius<=2000 and 0<tolerance<radius,'projection')
 for n in (8,12,16,24,32,48,64,96,128,192,256):
  if radius*(1-math.cos(math.pi/n))<=tolerance:return n
 raise ValueError('no certified level')
def cylinder(n):
 a=2*np.pi*np.arange(n)/n
 v=[(float(x),float(y),z) for z in (-1.,1.) for x,y in zip(np.cos(a),np.sin(a))]
 v.extend([(0.,0.,-1.),(0.,0.,1.)]);f=[]
 for i in range(n):
  j=(i+1)%n
  f.extend([(i,j,i+n),(i+n,j,j+n),(2*n,j,i),(2*n+1,i+n,j+n)])
 return v,f
def compare(r,n):
 # 36 axial rotations, 1024 rays per silhouette. Independent support function check.
 v,f=cylinder(n);fixed,_,parts=orient(v,f);require(not parts[0]['flipped'],'normals')
 a=np.linspace(0,2*math.pi,1024,endpoint=False);x=np.stack((np.cos(a),np.sin(a)),axis=1)
 p=np.array(v[:n])[:,:2]
 worst=0
 for t in np.linspace(0,math.pi/n,36):
  c,s=math.cos(t),math.sin(t);rot=np.array([[c,-s],[s,c]])
  projected=(x@rot@p.T).max(1)
  worst=max(worst,float(np.max(1-projected))*r)
 return dict(radius=r,segments=n,triangles=len(f),buffer_bytes=len(v)*12+len(f)*6,worst_px=worst,analytic_bound=r*(1-math.cos(math.pi/n)))
def bench(sample):
 n=sample['segments'];r=sample['radius']
 v,f=cylinder(n)
 p=np.array(v,dtype=np.float32);tri=np.array(f,dtype=np.uint16)
 t=time.perf_counter();acc=0
 for i in range(300):
  a=i*.011;c,s=math.cos(a),math.sin(a);rot=np.array([[c,-s,0],[s,c,0],[0,0,1]],dtype=np.float32)
  acc+=float((p@rot.T)[tri].sum())
 sample['transform_ms_300']=(time.perf_counter()-t)*1e3
 return sample
if __name__=='__main__':
 data=[]
 for r in [24,72,140,300,500]:
  a=bench(compare(r,choose(r)));b=compare(r,8)
  require(a['worst_px']<=.75 and b['worst_px']>.75,'control')
  data.append([a,b])
 out=dict(levels=data,baseline=bench(compare(500,192)),scope='convex cylinder, orthographic end cap projection, 36 angles, no visual release')
 print([(a['radius'],a['segments'],round(a['worst_px'],3)) for a,b in data])
 Path('phase2/lod.json').write_text(json.dumps(out,indent=2))

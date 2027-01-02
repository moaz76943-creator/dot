"""Conservative offline repair for separated convex solids. No loader, no external URI."""
from mesh import shell,need
import numpy as np
from collections import defaultdict
def orient(vertices,triangles):
 p=np.asarray(vertices,dtype=float);t=np.asarray(triangles)
 need(p.ndim==2 and p.shape[1]==3 and 4<=len(p)<=4096 and np.isfinite(p).all())
 need(t.ndim==2 and t.shape[1]==3 and t.dtype.kind in 'iu' and 4<=len(t)<=8192 and t.min()>=0 and t.max()<len(p))
 need(len(np.unique(p,axis=0))==len(p))
 bynode=defaultdict(set)
 for j,face in enumerate(t):
  need(len(set(face))==3)
  for i in face:bynode[int(i)].add(j)
 need(len(bynode)==len(p))
 todo=set(bynode);out=t.copy();parts=[];boxes=[]
 while todo:
  seen=set();faces=set();q=[min(todo)]
  while q:
   v=q.pop()
   if v in seen:continue
   seen.add(v)
   for j in bynode[v]:
    if j not in faces:faces.add(j);q.extend(t[j].tolist())
  todo-=seen
  indices=sorted(seen);local={v:i for i,v in enumerate(indices)};points=p[indices];lo=points.min(0);hi=points.max(0)
  need(all(np.any((hi<l)|(lo>h)) for l,h in boxes));boxes.append((lo,hi))
  rows=sorted(faces);vol=shell(points-points.mean(0),[tuple(local[i] for i in t[j]) for j in rows])
  if vol<0:out[rows]=out[rows][:,[0,2,1]]
  # Reject pinched vertices, disconnected links and nonconvex shapes.
  for v in indices:
   links={}
   for j in bynode[v]:
    f=out[j].tolist();a=f.index(v);links[f[(a+1)%3]]=f[(a+2)%3]
   start=next(iter(links));u=start
   for _ in range(len(links)):need(u in links);u=links.pop(u)
   need(u==start and not links)
  for j in rows:
   a,b,c=p[out[j]];n=np.cross(b-a,c-a)
   need(np.max((points-a)@n)<=1e-9*np.linalg.norm(n))
  parts.append(dict(ids=rows,original_signed_volume=float(vol),flipped=bool(vol<0)))
 a,b,c=p[out].transpose(1,0,2);normals=np.cross(b-a,c-a)
 return out,normals/np.linalg.norm(normals,axis=1)[:,None],parts

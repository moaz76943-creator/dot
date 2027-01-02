"""Reject by default. Only one tightly packed position/index mesh. No loader."""
import struct,json,math,hashlib
from collections import Counter
def need(v):
 if not v:raise ValueError('HOLD')
def shell(v,faces):
 need(len(faces)>=4 and all(len(set(f))==3 for f in faces))
 edges=Counter((a,b) for f in faces for a,b in zip(f,f[1:]+f[:1]))
 need(all(n==1 and edges[b,a]==1 for (a,b),n in edges.items()))
 seen={0}
 adj={i:set() for i in range(len(v))}
 for a,b in edges:adj[a].add(b)
 todo=[0]
 while todo:
  for b in adj[todo.pop()]-seen:seen.add(b);todo.append(b)
 need(len(seen)==len(v))
 vol=0
 for i,j,k in faces:
  a,b,c=v[i],v[j],v[k]
  u=[b[d]-a[d] for d in range(3)];w=[c[d]-a[d] for d in range(3)]
  n=[u[d-2]*w[d-1]-u[d-1]*w[d-2] for d in range(3)]
  need(sum(t*t for t in n)>1e-18);vol+=sum(a[d]*n[d] for d in range(3))/6
 need(abs(vol)>1e-10)
 return vol
def unique(pairs):
 d=dict(pairs);need(len(d)==len(pairs));return d
def inspect_glb(blob,expected):
 return shell(*_decode_pair(blob,expected))
def _decode_pair(blob,expected):
 need(48<=len(blob)<=4_194_304 and hashlib.sha256(blob).hexdigest()==expected)
 magic,ver,n,j,kind=struct.unpack_from('<4sIII4s',blob)
 need((magic,ver,n,kind)==(b'glTF',2,len(blob),b'JSON') and j<=65536 and j%4==0 and 28+j<n)
 size,kind=struct.unpack_from('<I4s',blob,20+j);need(kind==b'BIN\0' and size==n-28-j and size%4==0)
 doc=json.loads(blob[20:20+j].decode('utf8'),object_pairs_hook=unique)
 a,b=doc['accessors'];nv,ni=a['count'],b['count']
 need(type(nv)==type(ni)==int and 4<=nv<=65535 and 12<=ni<=150000 and ni%3==0)
 length=nv*12+ni*2;need(length<=size<=length+3)
 v=list(struct.iter_unpack('<fff',blob[28+j:28+j+nv*12]));faces=list(struct.iter_unpack('<HHH',blob[28+j+nv*12:28+j+length]))
 need(all(math.isfinite(x) and abs(x)<1e4 for p in v for x in p) and max(map(max,faces))<nv)
 need(json.dumps(doc,sort_keys=True)==json.dumps(schema(v,ni),sort_keys=True))
 return v,faces
def schema(v,ni):
 return dict(asset=dict(version='2.0'),scene=0,scenes=[dict(nodes=[0])],nodes=[dict(mesh=0)],meshes=[dict(primitives=[dict(attributes=dict(POSITION=0),indices=1)])],buffers=[dict(byteLength=len(v)*12+ni*2)],bufferViews=[dict(buffer=0,byteLength=len(v)*12),dict(buffer=0,byteOffset=len(v)*12,byteLength=ni*2)],accessors=[dict(bufferView=0,componentType=5126,count=len(v),type='VEC3',min=list(map(min,zip(*v))),max=list(map(max,zip(*v)))),dict(bufferView=1,componentType=5123,count=ni,type='SCALAR')])
def fixture(reverse=False,extra=None):
 v=[(0.,0.,0.),(1.,0.,0.),(0.,1.,0.),(0.,0.,1.)];faces=[(0,2,1),(0,1,3),(0,3,2),(1,2,3)]
 d=schema(v,12);d.update(extra or {})
 j=json.dumps(d).encode();j+=b' '*(-len(j)%4)
 b=b''.join(struct.pack('<fff',*p) for p in v)+b''.join(struct.pack('<HHH',*(p[::-1] if reverse else p)) for p in faces)
 return struct.pack('<4sIII4s',b'glTF',2,28+len(j)+len(b),len(j),b'JSON')+j+struct.pack('<I4s',len(b),b'BIN\0')+b

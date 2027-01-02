"""Opt-in data-only lab path. Never makes a render authorization."""
from mesh import _decode_pair,need,schema
from shells import orient
import json,struct,hashlib
from pathlib import Path
def sha(b):return hashlib.sha256(b).hexdigest()
def write_data(v,f):
 j=json.dumps(schema(v,3*len(f))).encode();j+=b' '*(-len(j)%4)
 b=b''.join(struct.pack('<fff',*p) for p in v)+b''.join(struct.pack('<HHH',*p) for p in f)
 b+=bytes(-len(b)%4)
 return struct.pack('<4sIII4s',b'glTF',2,28+len(j)+len(b),len(j),b'JSON')+j+struct.pack('<I4s',len(b),b'BIN\0')+b
def process(path,expected):
 need(not path.is_symlink() and path.is_file() and path.stat().st_size<=4194304)
 with path.open('rb') as fp:blob=fp.read(4194305)
 v,f=_decode_pair(blob,expected)
 faces,normals,report=orient(v,f)
 corrected=write_data(v,faces.tolist())
 vv,ff=_decode_pair(corrected,sha(corrected))
 _,nn,verify=orient(vv,ff)
 need(vv==v and not any(x['flipped'] for x in verify) and (nn==normals).all())
 return corrected,dict(sha=sha(blob),derived=sha(corrected),triangles=len(f),parts=report,license='Original Astra synthetic QA fixture only, internal review',release='HOLD')
def pair():
 v=[(0.,0.,0.),(1.,0.,0.),(0.,1.,0.),(0.,0.,1.)]
 f=[(0,2,1),(0,1,3),(0,3,2),(1,2,3)]
 return write_data(v+[tuple(x+3 for x in p) for p in v],f+[tuple(i+4 for i in p[::-1]) for p in f])
if __name__=='__main__':
 path=Path('phase2/negative.glb');path.write_bytes(pair())
 b,r=process(path,sha(pair()))
 Path('phase2/corrected.glb').write_bytes(b)
 Path('phase2/glb.json').write_text(json.dumps(r,indent=2))

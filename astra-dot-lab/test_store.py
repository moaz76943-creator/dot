from store import *
import unittest
from concurrent.futures import ThreadPoolExecutor
class Storage(unittest.TestCase):
 def test_store(self):
  src=Path('proof/h3.mp4');exp=evidence(src)
  recipe=dict(visual=exp['bytes'],audio='silent',captions='none',fonts=[],encoder='test',runtime='v1')
  key=identity('mux',recipe);self.assertNotEqual(key,identity('mux',dict(recipe,fonts=['new'])))
  with self.assertRaises(ValueError):identity('visual',{})
  with tempfile.TemporaryDirectory() as d:
   cache=Store(d)
   def broken(p):
    p.write_bytes(b'partial');raise InterruptedError()
   with self.assertRaises(InterruptedError):cache.resolve(key,exp,broken)
   calls=[]
   def build(p):calls.append(1);shutil.copyfile(src,p)
   with ThreadPoolExecutor(2) as pool:
    a,b=pool.map(lambda _:Store(d).resolve(key,exp,build),range(2))
   self.assertEqual(len(calls),1);self.assertEqual({a[1],b[1]},{'stored','hit'})
   with self.assertRaises(ValueError):cache.resolve(key,{},build)
   self.assertEqual(evidence(a[0]),exp)

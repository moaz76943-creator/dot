from repair_glb import *
import unittest
from temporal import experiment
from mesh import inspect_glb
class Proof(unittest.TestCase):
 def test_glb_path(self):
  path=Path('phase2/negative.glb')
  with self.assertRaises(ValueError):process(path,'wrong')
  with self.assertRaises(ValueError):inspect_glb(pair(),sha(pair()))
  b,r=process(path,sha(pair()))
  self.assertEqual([p['flipped'] for p in r['parts']],[False,True])
  self.assertEqual(b,Path('phase2/corrected.glb').read_bytes())
  self.assertEqual(process(Path('phase2/corrected.glb'),sha(b))[0],b)
 def test_motion_in_camera(self):
  d=experiment();ids=list(range(18,34))
  self.assertGreater(d['freeze']['global_min'],1)
  self.assertEqual(d['normal']['mismatch'],[])
  self.assertEqual(d['freeze']['frozen'],ids)
  self.assertEqual(d['ghost']['blend'],ids)
  self.assertEqual(d['blackout']['mismatch'],ids)

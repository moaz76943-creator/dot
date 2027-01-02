from receive import *
from lod import compare,choose
from unittest.mock import patch
import unittest
class Integrity(unittest.TestCase):
 def test_changed_pack(self):
  with tempfile.TemporaryDirectory() as d:
   path=Path(d)/'a.zip'
   with zipfile.ZipFile(path,'w') as z:
    z.writestr('state.json','{}');z.writestr('SHA256SUMS','a'*64+'  state.json\n')
   with self.assertRaisesRegex(ValueError,'member'):verify(path,digest(path))
   with self.assertRaisesRegex(ValueError,'outer digest'):verify(path,'0'*64)
 def test_projection(self):
  for r in [24,72,140,300,500]:
   self.assertLessEqual(compare(r,choose(r))['worst_px'],.75)
   self.assertGreater(compare(r,8)['worst_px'],.75)
  with self.assertRaises(ValueError):choose(-1)

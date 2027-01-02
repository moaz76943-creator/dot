import unittest,tempfile
from mobile_restore import resolve
from checkpoint import check
class Resume(unittest.TestCase):
 def test_changed_recipe(self):
  with self.assertRaisesRegex(ValueError,'recipe drift'):resolve(None,None,None,{},dict(stage='mobile'))
 def test_refuse(self):
  with self.assertRaises(ValueError):check(False)

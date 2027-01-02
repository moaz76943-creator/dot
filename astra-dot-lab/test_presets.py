import unittest,json,pathlib
class Presets(unittest.TestCase):
 def test_valid_ranges(self):
  p=json.loads(pathlib.Path('materials.json').read_text())
  self.assertEqual(len(p),7)
  for item in p.values():
   for k,v in item.items():self.assertTrue(1<=v<=2.333 if k=='ior' else 0<=v<=1)
   if item.get('transmission'):self.assertEqual(item['opacity'],1)
  self.assertLess(p['polished_metal']['roughness'],p['satin_metal']['roughness'])

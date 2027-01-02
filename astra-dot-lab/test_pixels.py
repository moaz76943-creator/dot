import unittest,json
from pixel_review import intervals
from pathlib import Path
class Visual(unittest.TestCase):
 def test_regression(self):
  d=json.loads(Path('phase2/pixels.json').read_text())
  bad=d['Dot-039-REJECTED-v4-master-title-overlap.mp4'];good=d['Dot-039-master.mp4']
  self.assertEqual((bad['frames'],good['frames']),(760,760))
  self.assertEqual(bad['alert_ranges'],[[146,202]])
  self.assertEqual(good['alerts'],0)
  self.assertEqual(intervals([4,5,6,8,10,11]),[[4,6],[8,8],[10,11]])
 def test_paired(self):
  w=json.loads(Path('phase2/pixels.json').read_text())['window']
  self.assertEqual((w['frames'],w['paired']),(842,60))
  self.assertLess(w['median_delta_y'],8)

from audit import *
import unittest
class Pair(unittest.TestCase):
 def test_pair(self):
  d=json.loads(Path('phase2/foil-pair.json').read_text());p=Path('phase2/Foil-Faces.mp4')
  self.assertEqual(sha(p.read_bytes()),d['sha'])
  self.assertEqual(int(run('ffprobe','-v','error','-select_streams','v','-count_frames','-show_entries','stream=nb_read_frames','-of','csv=p=0',p)),120)
  self.assertGreater(d['outer_changed'],500)
  self.assertEqual(d['other_changed'],0)
  self.assertEqual(sum(x['boundary_pixels'] for x in d['masks'].values()),0)

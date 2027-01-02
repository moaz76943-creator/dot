import unittest,json
from audit import run
from pathlib import Path
class Window(unittest.TestCase):
 def test_no_false_difference(self):
  trials=json.loads(Path('phase2/window-ab.json').read_text())
  self.assertEqual(len(trials),3)
  for t in trials:
   self.assertLess(t['diff_fraction'][0],.005)
   self.assertGreater(t['diff_fraction'][2],.08)
  a=json.loads(run('ffprobe','-v','error','-count_frames','-show_entries','stream=nb_read_frames,avg_frame_rate,sample_aspect_ratio','-of','json','phase2/Window-ABC.mp4'))['streams']
  self.assertEqual(a,[dict(nb_read_frames='225',avg_frame_rate='30/1',sample_aspect_ratio='1:1')])
 def test_caption_sequence(self):
  cases=json.loads(Path('phase2/captions.json').read_text())
  self.assertGreater(cases[0]['overlap_frames'],0)
  self.assertEqual(cases[0]['passing'],0)
  self.assertEqual([(x['x'],x['y'],x['gray']) for x in cases if x['passing']==75],[(765,1550,255)])

from audit import *
from relocate import candidate
import unittest
class Overlay(unittest.TestCase):
 def test_negative(self):
  with self.assertRaises(ValueError):candidate(b'Dialogue: 0,hello')
  with self.assertRaises(ValueError):candidate(b'')
 def test_compare(self):
  docs=[json.loads(Path('phase2/'+f+'.json').read_text()) for f in ['oven-caption','oven-caption-1534','oven-caption-1366','oven-adaptive']]
  self.assertEqual([x['low'] for x in docs],[85,7,179,0])
  for x in docs:
   self.assertEqual(x['unsafe'],[])
   self.assertEqual(x['bad_clock'],[798])
   self.assertEqual(x['frames'],806)
  self.assertEqual([i for i,c in docs[0]['per_frame']],[i for i,c in docs[3]['per_frame']])
 def test_audio(self):
  d=json.loads(Path('phase2/caption-replay.json').read_text())
  self.assertTrue(d['aac_identical'] and d['levels']['levels'])
  self.assertEqual(d['output_frames'],806)
 def test_end_alignment(self):
  d=json.loads(Path('phase2/endfix.json').read_text())
  self.assertTrue(d['aac_identical'] and d['levels']['levels'])
  self.assertEqual(d['tail_from_795'][3:],[0]*8)
  self.assertGreater(json.loads(Path('phase2/endclock.json').read_text())['798'],10000)

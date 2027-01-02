import unittest,numpy as np
from continuity import segment_gain,boundary_discontinuities,InputError
SR=16000
def tone(seconds=18,amp=.2,channels=1,freq=220):
 t=np.arange(round(seconds*SR),dtype=np.float64)/SR
 a=(amp*np.sin(2*np.pi*freq*t)).astype(np.float32)
 return np.ascontiguousarray(np.repeat(a[:,None],channels,axis=1))
class TestContinuity(unittest.TestCase):
 def test_planted_gain_passes_integrated_RMS_proxy_not_segment(self):
  # Global RMS remains identical after compensating whole-file gain, but
  # this is not measured EBU R128 LUFS (separate actual FFmpeg fixture below).
  base=tone(22);x=base.copy();x[8*SR:14*SR]*=10**(-9/20)
  x*=np.sqrt(np.mean(base**2)/np.mean(x**2));self.assertAlmostEqual(float(np.mean(base**2)),float(np.mean(x**2)),places=6)
  r=segment_gain(x,SR);self.assertEqual(r["status"],"HOLD_SEGMENT_GAIN");self.assertGreaterEqual(len(r["channels"][0]["events"]),2)
 def test_clean_and_pauses(self):
  x=tone(24);x[7*SR:10*SR]=0;x[15*SR:17*SR]=0
  self.assertEqual(segment_gain(x,SR)["status"],"PASS_SAMPLED_GAIN_PROXY")
  self.assertEqual(segment_gain(tone(),SR)["status"],"PASS_SAMPLED_GAIN_PROXY")
 def test_channel_local_gain_not_hidden(self):
  x=tone(22,channels=2);x[8*SR:14*SR,1]*=.35
  r=segment_gain(x,SR);self.assertEqual(r["channels"][0]["status"],"PASS_SAMPLED_GAIN_PROXY");self.assertEqual(r["channels"][1]["status"],"HOLD_SEGMENT_GAIN_DEVIATION")
 def test_missing_activity_and_short(self):
  self.assertEqual(segment_gain(np.zeros((10*SR,1),np.float32),SR)["status"],"HOLD_SEGMENT_GAIN")
  self.assertEqual(segment_gain(tone(3),SR)["status"],"HOLD_INSUFFICIENT_DURATION")
  x=tone(20,channels=2);x[:,1]=0;self.assertEqual(segment_gain(x,SR)["status"],"HOLD_SEGMENT_GAIN")
 def test_continuous_tone(self):
  x=tone(3);self.assertEqual(boundary_discontinuities(x,SR,[SR,2*SR])["status"],"PASS_SAMPLED_BOUNDARIES")
 def test_hard_phase_splice(self):
  x=tone(3);b=SR+18;x[b:]*=-1;r=boundary_discontinuities(x,SR,[b]);self.assertEqual(r["boundaries"][0]["channels"][0]["status"],"HOLD_DISCONTINUITY")
 def test_dc_shift_and_stereo(self):
  x=tone(3,channels=2);x[SR:,1]+=.27;r=boundary_discontinuities(x,SR,[SR]);self.assertEqual(r["boundaries"][0]["channels"][0]["status"],"PASS_SAMPLED_BOUNDARY");self.assertEqual(r["boundaries"][0]["channels"][1]["status"],"HOLD_DISCONTINUITY")
 def test_zero_cross_slope_bend(self):
  x=tone(3,amp=.55,freq=100);b=SR;x[b:]*=-1;r=boundary_discontinuities(x,SR,[b]);self.assertEqual(r["status"],"HOLD_BOUNDARIES")
 def test_plosive_ambiguity_no_edits(self):
  x=tone(3,amp=.02);b=SR;k=np.arange(120);x[b:b+120,0]+=(.5*np.sin(np.pi/2*k+.7)*np.exp(-k/80)).astype(np.float32)
  r=boundary_discontinuities(x,SR,[b]);self.assertEqual(r["boundaries"][0]["channels"][0]["status"],"HOLD_TRANSIENT_AMBIGUITY");self.assertFalse(r["automatic_edits"])
 def test_boundary_context_and_silent(self):
  self.assertEqual(boundary_discontinuities(tone(2),SR,[1])["boundaries"][0]["status"],"HOLD_INSUFFICIENT_CONTEXT")
  self.assertEqual(boundary_discontinuities(np.zeros((SR,1),np.float32),SR,[SR//2])["status"],"HOLD_BOUNDARIES")
 def test_invalid(self):
  for a in [[],np.array([1],dtype=np.float32),np.zeros((100,3),np.float32),np.array([[np.nan]],np.float32),np.array([[1.1]],np.float32),np.zeros((10,1),np.int16),np.zeros((10,2),np.float32)[:,::2]]:
   with self.assertRaises(InputError):segment_gain(a,SR)
  for b in [[],[0],[True],[SR,SR],[SR,100],[9*SR]]:
   with self.assertRaises(InputError):boundary_discontinuities(tone(3),SR,b)
if __name__=="__main__":unittest.main(verbosity=2)

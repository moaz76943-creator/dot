import unittest
import numpy as np
from motion_rehearsal import inspect
def shot(id,a,b,roi=None):return {'id':id,'start':a,'end':b,'roi':roi}
def fixture(n=30,h=96,w=54):return np.full((n,h,w),40,np.uint8)
def got(f,shots,idx=None,mode='native30'):
    return inspect(f,list(range(len(f))) if idx is None else idx,shots,cadence=mode)
class Tests(unittest.TestCase):
    def test_quiet_burst_at_observed_cut(self):
        a=fixture();a[15:]=150;r=got(a,[shot('a',0,15),shot('b',15,30)])
        q=r['cut_diagnostics'][0];self.assertEqual(q['status'],'OBSERVED_QUIET_TO_BURST_RISK');self.assertEqual(q['preceding_quiet_frames'],12)
        self.assertFalse(r['overrides_actual_gate'])
    def test_static_full_native(self):
        r=got(fixture(),[shot('a',0,30)]);s=r['shots'][0]
        self.assertEqual(s['coverage'],'FULL_NATIVE_INPUT');self.assertEqual(s['global']['active_ratio'],0);self.assertEqual(s['global']['longest_quiet_frames'],27)
    def test_steady_motion_active(self):
        a=fixture()
        for i in range(30):a[i,10:70,i:i+12]=220
        r=got(a,[shot('a',0,30)]);self.assertEqual(r['shots'][0]['global']['active_ratio'],1)
    def test_local_movement_in_globally_quiet_frame(self):
        a=fixture(h=192,w=108)
        for i in range(30):a[i,50:58,20+i//3:24+i//3]=220
        r=got(a,[shot('a',0,30,(18,47,37,61))]);s=r['shots'][0]
        self.assertEqual(s['global']['active_ratio'],0);self.assertGreater(s['local']['active_ratio'],.8)
    def test_global_background_motion_local_still(self):
        a=fixture()
        for i in range(30):a[i,:,:]=40+i*2;a[i,25:65,15:39]=100
        r=got(a,[shot('a',0,30,(15,25,39,65))]);s=r['shots'][0]
        self.assertEqual(s['global']['active_ratio'],1);self.assertEqual(s['local']['active_ratio'],0)
    def test_sampled_and_full_common_phase(self):
        a=fixture()
        for i in range(30):a[i,10:70,i:i+12]=220
        shots=[shot('a',0,30)]
        full=got(a,shots);sample=got(a[::3],shots,list(range(0,30,3)),'sampled10')
        self.assertEqual(full['shots'][0]['global'],sample['shots'][0]['global']);self.assertEqual(sample['shots'][0]['coverage'],'COMPLETE_SAMPLED_PHASE_ONLY')
    def test_partial_and_unseen_cut(self):
        a=fixture(12);r=got(a,[shot('a',0,30),shot('b',30,60)],list(range(6,18)))
        self.assertEqual(r['shots'][0]['coverage'],'PARTIAL_OR_NO_SAMPLE_COVERAGE');self.assertEqual(r['shots'][1]['global']['pair_count'],0);self.assertIsNone(r['shots'][1]['global']['active_ratio'])
        self.assertEqual(r['cut_diagnostics'][0]['status'],'UNKNOWN_BOUNDARY_NOT_OBSERVED')
    def test_multiple_unresolved_cuts_between_samples(self):
        a=fixture(4);r=got(a,[shot('a',0,1),shot('b',1,2),shot('c',2,12)],list(range(0,12,3)),'sampled10')
        self.assertTrue(all(q['status']=='UNKNOWN_MULTIPLE_BOUNDARIES_IN_SAMPLE_PAIR' for q in r['cut_diagnostics']))
    def test_partial_quiet_before_burst_is_unknown(self):
        a=fixture(12);a[6:]=150
        r=got(a,[shot('a',0,15),shot('b',15,30)],list(range(9,21)))
        self.assertEqual(r['cut_diagnostics'][0]['status'],'UNKNOWN_INSUFFICIENT_PRE_CUT_COVERAGE')
    def test_cut_after_moving_no_risk(self):
        a=fixture()
        for i in range(15):a[i,10:70,i:i+12]=220
        a[15:]=180;r=got(a,[shot('a',0,15),shot('b',15,30)])
        self.assertEqual(r['cut_diagnostics'][0]['status'],'OBSERVED_NO_RISK_IN_SAMPLES')
    def test_unknown_no_roi(self):self.assertEqual(got(fixture(),[shot('a',0,30)])['shots'][0]['local_status'],'UNKNOWN_NO_DECLARED_ROI')
    def test_bad_cadence_and_clock(self):
        a=fixture()
        for idx,mode in [(list(range(30)),'sampled10'),([0]*30,'native30'),(list(range(29)),'native30'),(list(range(30)),'fps29.97')]:
            with self.assertRaises(ValueError):got(a,[shot('a',0,100)],idx,mode)
    def test_bad_dimensions_or_types(self):
        with self.assertRaises(ValueError):got(fixture().astype(float),[shot('a',0,30)])
        with self.assertRaises(ValueError):got(fixture(h=100,w=60),[shot('a',0,30)])
    def test_bad_shot_boundaries_roi(self):
        a=fixture()
        for shots in ([shot('a',0,15),shot('b',16,30)],[shot('a',0,20),shot('b',19,30)],[shot('a',0,15),shot('A',15,30)],[shot('a',1,30)],[shot('a',0,30,(0,0,100,100))]):
            with self.assertRaises(ValueError):got(a,shots)
if __name__=='__main__':unittest.main()

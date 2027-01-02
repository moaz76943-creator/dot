import unittest
import numpy as np
from matched_state import inspect

T=[[40,50,100,100]]
C=[[5,5,30,35],[130,230,175,290]]

def fixture():
    y,x=np.indices((320,180));a=(30+(x*13+y*7)%160).astype(np.uint8)
    before=np.stack([a,a,a],axis=2);after=before.copy()
    return before,after
def change(a,r,value):
    x,y,X,Y=r;a[y:Y,x:X]=value
def got(pair,**kw):
    opts=dict(native_size=[180,320],target_rois=T,control_rois=C,intent="orientation_change",
              verified_source_alignment=True,verified_independent_intent=True);opts.update(kw)
    return inspect(*pair,**opts)
class Tests(unittest.TestCase):
    def test_identical(self):
        r=got(fixture());self.assertEqual(r["status"],"NO_TARGET_CHANGE_AT_ADVISORY_THRESHOLD")
        self.assertIsNone(r["target_to_control_change_mad_ratio"]);self.assertIsNone(r["target_to_control_changed_support_ratio"])
        self.assertFalse(r["physical_process_proven"]);self.assertFalse(r["object_identity_proven"])
    def test_local_change(self):
        a,b=fixture();change(b,T[0],250);r=got((a,b))
        self.assertEqual(r["status"],"LOCALIZED_TARGET_CHANGE_OBSERVED_ADVISORY_ONLY")
        self.assertEqual(r["control"]["changed_pixels"],0);self.assertGreater(r["target"]["changed_support"],.9)
        self.assertIsNone(r["target_to_control_change_mad_ratio"]);self.assertFalse(r["overrides_actual_gate"])
    def test_small_noise_control_ratio(self):
        a,b=fixture();change(b,T[0],250)
        x,y,X,Y=C[0];b[y:Y,x:X]+=1
        r=got((a,b));self.assertGreater(r["target_to_control_change_mad_ratio"],1);self.assertIsNone(r["target_to_control_changed_support_ratio"])
    def test_global_shift(self):
        a,b=fixture();b=np.roll(a,2,axis=1);r=got((a,b))
        self.assertIn("control region changed",r["reason"])
    def test_global_light_change(self):
        a,b=fixture();b+=20;r=got((a,b))
        self.assertEqual(r["status"],"HOLD_MATCHED_STATE_EVIDENCE")
    def test_single_control_changed(self):
        a,b=fixture();change(b,C[0],250);r=got((a,b))
        self.assertEqual(r["status"],"HOLD_MATCHED_STATE_EVIDENCE")
    def test_weak_texture(self):
        a,b=fixture();change(a,C[0],100);change(b,C[0],100)
        self.assertIn("weakly textured",got((a,b))["reason"])
    def test_target_overlap_control(self):
        self.assertIn("overlap",got(fixture(),target_rois=[C[0]])["reason"])
    def test_two_controls_overlap(self):
        self.assertIn("overlap",got(fixture(),control_rois=[C[0],C[0]])["reason"])
    def test_target_rois_overlap(self):
        self.assertIn("overlap",got(fixture(),target_rois=[T[0],T[0]])["reason"])
    def test_missing_attestation(self):
        self.assertIn("attestations",got(fixture(),verified_source_alignment=1)["reason"])
        self.assertIn("attestations",got(fixture(),verified_independent_intent=False)["reason"])
    def test_missing_region_or_intent(self):
        self.assertEqual(got(fixture(),control_rois=None)["status"],"HOLD_MATCHED_STATE_EVIDENCE")
        self.assertEqual(got(fixture(),intent=None)["status"],"HOLD_MATCHED_STATE_EVIDENCE")
    def test_empty_controls(self):
        self.assertEqual(got(fixture(),control_rois=[])["status"],"HOLD_MATCHED_STATE_EVIDENCE")
    def test_invalid_roi(self):
        for r in [[0,0,0,10],[0,0,2,2],[-1,0,20,20],[0,0,180,321],[False,0,20,20]]:
            with self.assertRaises(ValueError):got(fixture(),target_rois=[r])
    def test_wrong_shape_and_native(self):
        a,b=fixture()
        with self.assertRaises(ValueError):got((a,b[:-1]))
        with self.assertRaises(ValueError):got((a,b),native_size=[90,160])
    def test_wrong_dtype(self):
        a,b=fixture()
        with self.assertRaises(ValueError):got((a,b.astype(float)))
    def test_coverage_exact(self):
        r=got(fixture());self.assertEqual(r["target"]["pixels"],3000)
        self.assertAlmostEqual(r["target"]["frame_coverage"],3000/(180*320))
    def test_low_target_support(self):
        a,b=fixture();b[60,60]=255;r=got((a,b))
        self.assertEqual(r["status"],"LOW_TARGET_CHANGE_EVIDENCE_ADVISORY_ONLY")
    def test_input_immutable(self):
        a,b=fixture();c=a.copy();d=b.copy();got((a,b))
        self.assertTrue(np.array_equal(a,c));self.assertTrue(np.array_equal(b,d))
if __name__=="__main__":unittest.main()

import unittest,numpy as np
from feature_visibility import diagnose
ROI=(120,250,400,500)
def fixture(width=12,inner=220,outer=20):
    a=np.full((960,540,3),outer,dtype=np.uint8);a[340:340+width,140:380]=inner;return a
def got(a,width=12,**kw):return diagnose(a,ROI,((270,340),(270,340+width)),**kw)
class Tests(unittest.TestCase):
 def test_broad_high_contrast_gap(self):
    r=got(fixture());self.assertEqual(r['status'],'ADVISORY_FEATURE_EVIDENCE_PRESENT');self.assertEqual(r['feature_width_px'],6);self.assertGreater(r['both_edges_min_delta'],150);self.assertFalse(r['semantic_approval'])
 def test_identical_width_invisible_feature(self):
    r=got(fixture(inner=24));self.assertEqual(r['status'],'HOLD_FEATURE_VISIBILITY_ADVISORY');self.assertLess(r['both_edges_min_delta'],12)
 def test_thin_high_contrast_feature_not_rescued(self):
    r=got(fixture(width=3),width=3);self.assertLess(r['feature_width_px'],3);self.assertIn('feature_below_preview_width_advisory',r['reasons'])
 def test_one_edge_not_claim_two_sides(self):
    a=fixture();a[352:500,140:380]=220
    q=got(a);self.assertEqual(q['status'],'HOLD_FEATURE_VISIBILITY_ADVISORY')
    z=got(a,edge_mode='one');self.assertEqual(z['status'],'ADVISORY_FEATURE_EVIDENCE_PRESENT');self.assertLess(z['both_edges_min_delta'],12);self.assertFalse(z['production_ready'])
 def test_scale_controls(self):
    r=got(fixture(width=12),width=12,target_width=180);self.assertEqual(r['feature_width_px'],4)
    a=fixture();big=np.repeat(np.repeat(a,2,axis=0),2,axis=1);q=diagnose(big,tuple(x*2 for x in ROI),((540,680),(540,704)));self.assertEqual(q['feature_width_px'],6);self.assertEqual(q['both_edges_min_delta'],got(a)['both_edges_min_delta'])
 def test_optional_no_roi_not_rejection(self):self.assertEqual(diagnose(None,None)['status'],'NOT_APPLICABLE_NO_DECLARED_PROBE')
 def test_insufficient_context(self):self.assertEqual(diagnose(fixture(),(260,338,280,354),((270,340),(270,352)))['status'],'HOLD_INSUFFICIENT_PROBE_CONTEXT')
 def test_bad_input(self):
    a=fixture();self.assertRaises(ValueError,diagnose,a,ROI,((0,0),(2,3)));self.assertRaises(ValueError,diagnose,a,ROI,((270,341),(270,341)));self.assertRaises(ValueError,diagnose,a.astype(float),ROI,((270,340),(270,352)));self.assertRaises(ValueError,got,a,target_width=250)
    class Sub(np.ndarray):pass
    self.assertRaises(ValueError,got,a.view(Sub))
 def test_reference_identity_distinguishes_bright_gap_from_dark_occluder(self):
    a=fixture();a[550:610,130:390]=220
    r=got(a,reference_roi=(150,558,370,602));self.assertEqual(r['status'],'ADVISORY_FEATURE_EVIDENCE_PRESENT');self.assertLess(r['reference']['inner_reference_delta'],1)
    b=fixture(inner=20,outer=220);b[550:610,130:390]=220
    q=got(b,reference_roi=(150,558,370,602));self.assertGreater(q['both_edges_min_delta'],150);self.assertEqual(q['status'],'ADVISORY_FEATURE_EVIDENCE_PRESENT');self.assertTrue(q['reference']['reference_mismatch_advisory']);self.assertFalse(q['semantic_approval'])
 def test_reference_bounds_and_no_overlap(self):
    a=fixture();self.assertRaises(ValueError,got,a,reference_roi=ROI);self.assertEqual(got(a,reference_roi=(10,10,12,12))['status'],'HOLD_INSUFFICIENT_REFERENCE_CONTEXT')
if __name__=='__main__':unittest.main()

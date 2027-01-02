import unittest
import numpy as np
from recurrence import diagnose
H,W=64,80
ROI=(8,8,52,48); REF=(56,8,76,48)
T=[i/10 for i in range(9)]
def fixture(offsets):
    y,x=np.indices((H,W));base=(55+(x*7+y*11)%108).astype(np.uint8)
    frames=[]
    for d in offsets:
        a=base.copy();a[18:35,18+d:30+d]=225;frames.append(a)
    return np.stack(frames)
def got(f,**kw):return diagnose(f,T,ROI,REF,**kw)
class Tests(unittest.TestCase):
    def test_exact_static(self):
        r=got(fixture([0]*9));self.assertEqual(r['status'],'STAGNATION_SUPPORTED_IN_DECLARED_REGIONS');self.assertEqual(r['distinct_hero_signatures'],1);self.assertFalse(r['overrides_gate'])
    def test_true_returning_local_motion(self):
        r=got(fixture([0,3,6,9,12,9,6,3,0]));self.assertEqual(r['status'],'RECURRENCE_SUPPORTED_INTERMEDIATE_VISUAL_CHANGE');self.assertGreater(len(r['active_intermediate_indices']),2);self.assertGreater(r['hero_path_mad_sum'],20);self.assertEqual(r['endpoint_mad'],0);self.assertFalse(r['production_ready'])
    def test_compression_noise_not_proof(self):
        a=fixture([0]*9);n=np.random.default_rng(42).integers(-1,2,size=a.shape,dtype=np.int16);a=np.clip(a.astype(np.int16)+n,0,255).astype(np.uint8)
        r=got(a);self.assertEqual(r['status'],'INCONCLUSIVE');self.assertGreater(r['distinct_hero_signatures'],1)
    def test_small_jitter_not_recurrence(self):
        a=fixture([0]*9);a[:,22,22]=[225,227,225,226,225,223,225,224,225]
        self.assertEqual(got(a)['status'],'INCONCLUSIVE')
    def test_camera_only_confounded(self):
        base=fixture([0]*9)[0];a=np.stack([np.roll(base,d,axis=1) for d in [0,1,2,3,4,3,2,1,0]])
        r=got(a);self.assertEqual(r['status'],'INCONCLUSIVE');self.assertIn('reference_changes_camera_or_light_or_scene_unknown',r['reasons'])
    def test_weak_reference(self):
        a=fixture([0,3,6,9,12,9,6,3,0]);a[:,8:48,56:76]=60
        self.assertIn('weak_reference_texture',got(a)['reasons'])
    def test_no_return(self):
        r=got(fixture([0,2,3,4,5,6,7,8,10]));self.assertIn('local_endpoint_does_not_return',r['reasons'])
    def test_pose_never_overrides_static_pixels(self):
        a=fixture([0]*9);r=got(a,pose_values=[0,1,2,3,4,3,2,1,0])
        self.assertEqual(r['status'],got(a)['status']);self.assertFalse(r['pose_corroboration']['authoritative'])
    def test_isolated_glitch_not_recurrence(self):
        a=fixture([0,0,0,9,0,0,0,0,0]);self.assertEqual(got(a)['status'],'INCONCLUSIVE')
    def test_malformed_timing_and_input(self):
        f=fixture([0]*9)
        for t in ([0]*9,[0,.1,.2,.3,.4,.5,.6,.7,float('nan')],[0,.1,.2,.3,.4,.5,.6,.7,1.0],T[:-1]):
            with self.assertRaises(ValueError):diagnose(f,t,ROI,REF)
        with self.assertRaises(ValueError):got(f.astype(float))
        with self.assertRaises(ValueError):diagnose(f,T,ROI,(12,12,40,32))
        with self.assertRaises(ValueError):got(f,pose_values=[0]*8)
    def test_missing_reference_unflagged(self):
        f=fixture([0]*9);self.assertEqual(diagnose(f,T,ROI)['status'],'INCONCLUSIVE');self.assertEqual(diagnose(f,T,ROI,REF,endpoint_flagged=False)['status'],'NOT_APPLICABLE_UNFLAGGED')
if __name__=='__main__':unittest.main()

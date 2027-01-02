import unittest
import numpy as np
from spatial_motion import inspect
IDS=[0,3,12,15,27,30,48,51,54,57]
PAIRS=[(IDS[i],IDS[i+1]) for i in range(0,len(IDS),2)]
SUB=(60,120,90,210);REF=(10,15,145,70);CTX=(45,95,115,235)
def base():
    y,x=np.indices((320,180));return (48+(x*9+y*5)%96).astype(np.uint8)
def fixture(size='small'):
    a=base();out=[]
    for i,f in enumerate(IDS):
        q=a.copy()
        if size=='small':q[140:155,65+(i%4)*2:69+(i%4)*2]=230
        if size=='large':q[100:240,25+(i%2)*55:95+(i%2)*55]=230
        out.append(q)
    return np.stack(out)
def got(a,**kw):
    defaults=dict(subject_roi=SUB,reference_roi=REF,context_roi=CTX)
    defaults.update(kw);return inspect(a,IDS,PAIRS,(0,60),**defaults)
class Tests(unittest.TestCase):
    def test_local_small_extent(self):
        r=got(fixture());self.assertEqual(r['pair_status_counts'],{'LOCAL_ACTION_SMALL_SPATIAL_EXTENT':5});self.assertFalse(r['overrides_actual_gate'])
    def test_broad_moving_subject(self):
        r=got(fixture('large'),subject_roi=(10,90,165,250),context_roi=(5,85,175,255))
        self.assertEqual(r['pair_status_counts'],{'BROAD_SUBJECT_CHANGE_IN_PAIR':5});self.assertFalse(r['semantic_approval'])
    def test_whole_frame_camera_warning(self):
        a=np.stack([np.roll(base(),3*(i%2),axis=1) for i in range(len(IDS))])
        r=got(a);self.assertEqual(r['pair_status_counts'],{'POSSIBLE_WHOLE_FRAME_CAMERA_OR_LIGHT_CHANGE':5})
        self.assertEqual(r['crop_advisory']['status'],'UNKNOWN_INSUFFICIENT_STABLE_LOCAL_PAIRS')
    def test_static_no_action(self):
        r=got(fixture('none'));self.assertEqual(r['pair_status_counts'],{'NO_SUPPORTED_LOCAL_ACTION_IN_PAIR':5})
    def test_small_noise_not_action(self):
        a=fixture('none');noise=np.random.default_rng(12).integers(-1,2,a.shape,dtype=np.int16)
        r=got(np.clip(a.astype(np.int16)+noise,0,255).astype(np.uint8));self.assertEqual(r['pair_status_counts'],{'NO_SUPPORTED_LOCAL_ACTION_IN_PAIR':5})
    def test_weak_reference_not_camera_proof(self):
        a=fixture();a[:,15:70,10:145]=50
        r=got(a);self.assertEqual(r['pair_status_counts'],{'UNKNOWN_WEAK_REFERENCE_TEXTURE':5})
    def test_missing_subject_or_reference(self):
        self.assertEqual(got(fixture(),subject_roi=None)['pair_status_counts'],{'UNKNOWN_SUBJECT_NOT_DECLARED':5})
        self.assertEqual(got(fixture(),reference_roi=None)['pair_status_counts'],{'UNKNOWN_REFERENCE_NOT_DECLARED':5})
    def test_crop_candidate_respects_context_and_ratio(self):
        r=got(fixture());c=r['crop_advisory'];self.assertEqual(c['status'],'GEOMETRIC_CROP_CANDIDATE_ONLY')
        x,y,X,Y=c['crop'];self.assertEqual((X-x)*16,(Y-y)*9)
        self.assertTrue(x<=CTX[0] and y<=CTX[1] and X>=CTX[2] and Y>=CTX[3]);self.assertGreater(c['median_changed_fraction_crop'],c['median_changed_fraction_full'])
    def test_crop_does_not_assert_late_action(self):
        a=fixture();a[-4:]=a[-4]
        r=got(a);self.assertEqual(r['supported_local_pairs_by_phase']['end'],0)
        self.assertEqual(r['crop_advisory']['status'],'GEOMETRIC_CROP_CANDIDATE_ONLY')
        self.assertFalse(r['production_ready'])
    def test_crop_no_context_or_full_width(self):
        self.assertEqual(got(fixture(),context_roi=None)['crop_advisory']['status'],'UNKNOWN_REQUIRED_CONTEXT_NOT_DECLARED')
        self.assertEqual(got(fixture(),context_roi=(0,0,180,320))['crop_advisory']['status'],'NO_TIGHTER_9_16_CROP_WHILE_PRESERVING_DECLARED_CONTEXT')
    def test_incomplete_phase_no_crop(self):
        r=inspect(fixture()[:2],IDS[:2],PAIRS[:1],(0,60),subject_roi=SUB,reference_roi=REF,context_roi=CTX)
        self.assertFalse(r['representative_coverage_complete']);self.assertEqual(r['crop_advisory']['status'],'UNKNOWN_INCOMPLETE_REPRESENTATIVE_COVERAGE')
    def test_disjoint_tiles_component(self):
        a=fixture('none');a[1::2,110:130,30:50]=230;a[1::2,270:290,150:170]=230
        r=got(a,subject_roi=(20,100,175,300),context_roi=(10,90,179,310));q=r['rows'][0]
        self.assertGreater(q['active_tile_fraction'],q['largest_component_tile_fraction'])
    def test_malformed_indices_and_pairs(self):
        a=fixture()
        for ids,pairs in [(IDS[:-1],PAIRS),([0]*len(IDS),PAIRS),(IDS,[(0,12)]),(IDS,[PAIRS[0],PAIRS[0]])]:
            with self.assertRaises(ValueError):inspect(a,ids,pairs,(0,60),subject_roi=SUB,reference_roi=REF)
        with self.assertRaises(ValueError):got(a.astype(float))
        with self.assertRaises(ValueError):got(a,reference_roi=SUB)
        with self.assertRaises(ValueError):got(a,reference_roi=(1,1,2,100))
    def test_unstable_reference_local_unknown(self):
        a=fixture();a[1::2,15:70,10:145]=180
        self.assertTrue(all(x['status'].startswith(('UNKNOWN_REFERENCE_CHANGED','POSSIBLE_WHOLE_FRAME')) for x in got(a)['rows']))
if __name__=='__main__':unittest.main()

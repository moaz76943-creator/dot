import unittest,hashlib
from advisory import check
def d(x):return hashlib.sha256(x.encode()).hexdigest()
def shot(id,a,b,base="A",action=None):
 return dict(id=id,frame_range=[a,b],base_sha256=d(base),camera_family="front",crop_mode="FIXED",
             crop_box=[0,0,1000000,1000000],subject_id="ring",pose_start_sha256=d(id+"start"),
             pose_end_sha256=d(id+"end"),trajectory_sha256=d(id+"trajectory"),
             action_id=action or id,semantic_relation="NEW_ACTION",continuity_group=None,semantic_review="DECLARED_ONLY")
def fixture():
 return dict(source_sha256=d("source"),ledger_sha256=d("ledger"),frames=90,fps=[30,1],
             attestations={k:True for k in ("source_shot_coverage_verified","base_asset_identity_verified",
                                            "declared_camera_crop_pose_source_verified")},
             shots=[shot("a",0,30),shot("b",30,60),shot("c",60,90,base="B")])
class Tests(unittest.TestCase):
 def hold(self,mut,reason):
    r=fixture();mut(r);q=check(r);self.assertEqual((q["status"],q["reason"]),("HOLD",reason))
 def test_dwell_runs(self):
    q=check(fixture());self.assertEqual(q["dwell"][d("A")]["share"],"2/3")
    self.assertEqual(q["base_runs"][0]["frames"],60)
    self.assertFalse(q["production_approval"])
 def test_near_crop(self):
    r=fixture();r["shots"][1]["crop_box"]=[20000,20000,980000,980000]
    p=check(r)["repeated_pairs"][0];self.assertTrue(p["near_same_setup"]);self.assertFalse(p["exact_fixed_crop"])
 def test_reviewed_continuity(self):
    r=fixture()
    for s in r["shots"][:2]:s.update(continuity_group="same",semantic_review="INDEPENDENTLY_REVIEWED",semantic_relation="CONTINUITY")
    p=check(r)["repeated_pairs"][0];self.assertEqual(p["semantic_relation"],"REVIEWED_CONTINUITY")
 def test_distinct_roles_not_proof(self):
    p=check(fixture())["repeated_pairs"][0];self.assertEqual(p["semantic_relation"],"DECLARED_DIFFERENT_ACTION_ONLY")
 def test_reviewed_distinct_action(self):
    r=fixture()
    for s in r["shots"][:2]:s["semantic_review"]="INDEPENDENTLY_REVIEWED"
    self.assertEqual(check(r)["repeated_pairs"][0]["semantic_relation"],"REVIEWED_DIFFERENT_ACTION")
 def test_pose_repeat(self):
    r=fixture();a,b=r["shots"][:2]
    for key in ("pose_start_sha256","pose_end_sha256","trajectory_sha256"):b[key]=a[key]
    p=check(r)["repeated_pairs"][0];self.assertTrue(p["exact_declared_trajectory"]);self.assertTrue(p["same_declared_pose_endpoints"])
 def test_dynamic_crop_unknown(self):
    r=fixture();r["shots"][1].update(crop_mode="DYNAMIC",crop_box=None,trajectory_sha256=None)
    q=check(r);self.assertIn("b",q["unknown_visual_identity_details"]);self.assertIsNone(q["repeated_pairs"][0]["fixed_crop_iou"])
 def test_base_nonadjacent(self):
    r=fixture();r["shots"][1]["base_sha256"]=d("B");r["shots"][2]["base_sha256"]=d("A")
    q=check(r);self.assertEqual(q["dwell"][d("A")]["frames"],60);self.assertEqual(len(q["base_runs"]),3)
 def test_overlap(self):
    self.hold(lambda r:r["shots"][1].update(frame_range=[29,60]),"E_COVERAGE")
 def test_missing_identity(self):
    self.hold(lambda r:r["attestations"].update(base_asset_identity_verified=False),"E_PROVENANCE")
 def test_bad_crop(self):
    self.hold(lambda r:r["shots"][1].update(crop_box=[0,0,1000001,1000000]),"E_CROP")
 def test_continuity_without_group(self):
    self.hold(lambda r:r["shots"][1].update(semantic_relation="CONTINUITY"),"E_CONTINUITY")
if __name__=="__main__":unittest.main()

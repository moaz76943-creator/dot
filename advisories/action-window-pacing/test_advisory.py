import unittest,hashlib
from advisory import check
def d(x):return hashlib.sha256(x.encode()).hexdigest()
def base():
 return dict(source_sha256=d("src"),intention_sha256=d("plan"),
             upstream_receipt_sha256=d("upstream"),
             upstream_status="ALL_ACTION_SHOT_RECEIPTS_ADVISORY_INTENT_PIXEL_CONSISTENT",
             fps=[30,1],first_frame=0,last_frame=24,
             attestations={k:True for k in ("intention_frozen_before_render",
                  "same_source_clock_and_frames_verified","unchanged_upstream_action_receipts_independently_verified",
                  "action_pairs_copied_exactly_from_receipts","cut_and_rest_labels_predeclared_verified",
                  "manual_semantic_review_pending")},windows=[action(0,[True,True,True,True])])
def action(start,states,step=6,sid=0,kind="TRANSLATE_VISIBLE_ENTITY"):
 pairs=[]
 for i,active in enumerate(states):
  a=start+i*step;b=a+step
  pairs.append(dict(frame_pair=[a,b],expected_local=[40000 if active else 0,0],
                    observed_relative=[40000 if active else 0,0],active=active))
 return dict(role="ACTION",shot_id=sid,interval=[start,start+len(states)*step],
             intended_motion=kind,planned_endpoint_delta=[40000*sum(states),0],
             receipt_sha256=d(str(start)),pairs=pairs)
def nonaction(role,start,end,sid=0):
 return dict(role=role,shot_id=sid,interval=[start,end],intended_motion="NONE",
             planned_endpoint_delta=[0,0],receipt_sha256=d(str(start)),pairs=[])
class Test(unittest.TestCase):
 def hold(self,fn,reason):
  r=base();fn(r);q=check(r)
  self.assertEqual((q["status"],q["reason"]),("HOLD",reason),q)
  self.assertFalse(q["production_approval"])
 def test_positive(self):
  q=check(base());self.assertEqual(q["status"],"ADVISORY_ACTION_PACING_CONSISTENT")
  self.assertFalse(q["production_approval"])
 def test_short_rest(self):
  r=base();r["last_frame"]=30;r["windows"]=[action(0,[True,True]),nonaction("REST",12,18),action(18,[True,True])]
  self.assertEqual(check(r)["status"],"ADVISORY_ACTION_PACING_CONSISTENT")
 def test_cut(self):
  r=base();r["last_frame"]=25;r["windows"]=[action(0,[True,True]),nonaction("CUT",12,13),action(13,[True,True],sid=1)]
  self.assertEqual(check(r)["status"],"ADVISORY_ACTION_PACING_CONSISTENT")
 def test_rotation_feature(self):
  r=base();r["windows"]=[action(0,[True]*4,kind="ROTATE_VISIBLE_FEATURE")]
  self.assertEqual(check(r)["status"],"ADVISORY_ACTION_PACING_CONSISTENT")
 def test_upstream_hold(self):
  self.hold(lambda r:r.update(upstream_status="HOLD"),"E_UPSTREAM_HOLD")
 def test_not_predeclared(self):
  self.hold(lambda r:r["attestations"].update(intention_frozen_before_render=False),"E_PROVENANCE")
 def test_tail_stricter_than_weak(self):
  def edit(r):r.update(last_frame=45,windows=[action(0,[True]*12+[False]*3,step=3)])
  self.hold(edit,"E_QUIET_ACTION_TAIL")
 def test_long_weak(self):
  def edit(r):r.update(last_frame=60,windows=[action(0,[True]*6+[False]*2+[True]*2)])
  self.hold(edit,"E_WEAK_ACTION")
 def test_rest_too_long(self):
  self.hold(lambda r:r.update(last_frame=33,windows=[action(0,[True]*4),nonaction("REST",24,33)]),"E_REST_TOO_LONG")
 def test_cut_not_motion(self):
  def edit(r):
   c=nonaction("CUT",12,13);c["pairs"]=[{}]
   r.update(last_frame=25,windows=[action(0,[True]*2),c,action(13,[True]*2,sid=1)])
  self.hold(edit,"E_REST_OR_CUT_CREDIT")
 def test_undeclared_cut(self):
  self.hold(lambda r:r.update(windows=[action(0,[True]*2),action(12,[True]*2,sid=1)]),"E_UNDECLARED_CUT")
 def test_sparse(self):
  self.hold(lambda r:r.update(last_frame=28,windows=[action(0,[True]*4,step=7)]),"E_SAMPLE_GAP")
 def test_false_active(self):
  self.hold(lambda r:r["windows"][0]["pairs"][0].update(observed_relative=[0,0]),"E_FALSE_ACTIVE")
 def test_wrong_intended_endpoint(self):
  self.hold(lambda r:r["windows"][0].update(planned_endpoint_delta=[1,0]),"E_ACTION_COVERAGE_OR_PLAN")
 def test_range_gap(self):
  self.hold(lambda r:r.update(last_frame=25),"E_FULL_COVERAGE")
 def test_quiet_across_windows(self):
  # Quiet tail 0.2s individually valid + declared rest 0.2s => global HOLD.
  def edit(r):r.update(last_frame=42,windows=[action(0,[True]*3+[False]),nonaction("REST",24,30),action(30,[True]*2)])
  self.hold(edit,"E_GLOBAL_QUIET_OR_LOW_ACTIVITY")
 def test_camera_only(self):
  self.hold(lambda r:r["windows"][0].update(intended_motion="CAMERA_PAN"),"E_INTENT")
if __name__=="__main__":unittest.main()

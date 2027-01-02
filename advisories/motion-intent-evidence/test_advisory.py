import hashlib, unittest
from advisory import check

def d(s):
    return hashlib.sha256(s.encode()).hexdigest()

def fixture(motion=True,camera=True):
    receipts={k:d(k) for k in ("source_sha256","plan_sha256","projection_receipt_sha256",
                       "pixel_receipt_sha256","frame_clock_receipt_sha256")}
    r=dict(**receipts,shot="CONTINUOUS_SHOT",fps=[30,1],pts_time_base=[1,15360],
           origin_pts=0,first_frame=0,last_frame=18,frame_size=[540,960],
           attestations={k:True for k in ("plan_frozen_before_render","exact_decoded_frames_verified",
               "projection_and_camera_verified_independently","actual_pixel_witnesses_verified_independently",
               "same_shot_without_cut_verified","caption_and_wipe_excluded",
               "entity_reference_witnesses_disjoint","source_bindings_verified")},
           entity="PHYSICAL_ENTITY_OR_FEATURE",reference="STATIONARY_SCENE_FEATURE",samples=[])
    for i in range(4):
        frame=i*6; cam=i*10000 if camera else 0
        move=i*40000 if motion else 0
        current=[200000+cam+move,300000]; ref=[700000+cam,500000]
        old=None if i==0 else [200000+cam+(i-1)*40000*(1 if motion else 0),300000]
        framehash=d("frame"+str(i))
        witness=lambda xy,name:dict(frame_sha256=framehash,mask_sha256=d(name+str(i)),
           centroid=xy[:],visible_pixels=600,declared_projected_pixels=800,
           visibility="INDEPENDENTLY_VERIFIED_VISIBLE",origin="ACTUAL_RENDERED_PIXEL_MASK_OR_TRACKED_ROI")
        r["samples"].append(dict(frame=frame,pts=frame*512,frame_sha256=framehash,
            shot_boundary="START" if i==0 else "END" if i==3 else "INTERIOR",
            camera_pose=[cam,0,0,0,0,0],entity_pose=[move,0,0,0,0,0],reference_pose=[0]*6,
            entity_projected=current,previous_entity_pose_projected_now=old,reference_projected=ref,
            entity_witness=witness(current,"hero"),reference_witness=witness(ref,"ref")))
    return r

class MotionTests(unittest.TestCase):
    def hold(self,fn,reason):
        r=fixture();fn(r);o=check(r)
        self.assertEqual((o["status"],o["reason"]),("HOLD",reason),o)
        self.assertFalse(o["production_approval"])
    def test_local_with_camera(self):
        o=check(fixture());self.assertEqual(o["status"],"ADVISORY_INTENT_PIXEL_CONSISTENT")
        self.assertEqual(o["active_sampled_fraction"],"1")
        self.assertEqual(o["diagnostics"][0]["camera_delta"],[10000,0])
        self.assertEqual(o["diagnostics"][0]["observed_relative"],[40000,0])
        self.assertFalse(o["production_approval"])
    def test_local_static_camera(self):
        self.assertEqual(check(fixture(camera=False))["status"],"ADVISORY_INTENT_PIXEL_CONSISTENT")
    def test_camera_only(self):
        o=check(fixture(motion=False))
        self.assertEqual((o["status"],o["reason"]),("HOLD","E_LOCAL_MOTION_INSUFFICIENT"))
        self.assertEqual(o["active_sampled_fraction"],"0")
    def test_hidden(self):
        self.hold(lambda r:r["samples"][1]["entity_witness"].update(visibility="HIDDEN"),"E_VISIBILITY")
    def test_occluded(self):
        self.hold(lambda r:r["samples"][1]["entity_witness"].update(visible_pixels=100),"E_VISIBILITY")
    def test_transform_only(self):
        self.hold(lambda r:r["samples"][1].pop("entity_witness"),"E_SAMPLE_SCHEMA")
    def test_invented_pixels(self):
        self.hold(lambda r:r["samples"][1]["entity_witness"].update(centroid=[200000,300000]),"E_PIXEL_PROJECTION_DISAGREEMENT")
    def test_sparse(self):
        def edit(r):
            r["samples"][1]["frame"]=7;r["samples"][1]["pts"]=7*512
        self.hold(edit,"E_SAMPLE_GAP")
    def test_cut(self):
        self.hold(lambda r:r["samples"][1].update(shot_boundary="CUT"),"E_SHOT_BOUNDARY")
    def test_stale_pts(self):
        self.hold(lambda r:r["samples"][1].update(pts=123),"E_FRAME_CLOCK")
    def test_stale_frame_binding(self):
        self.hold(lambda r:r["samples"][1]["entity_witness"].update(frame_sha256=d("stale")),"E_PIXEL_WITNESS")
    def test_reference_pose_moves(self):
        self.hold(lambda r:r["samples"][1].update(reference_pose=[1,0,0,0,0,0]),"E_REFERENCE_MOVED")
    def test_caption_motion_role(self):
        self.hold(lambda r:r.update(entity="CAPTION"),"E_ROLE")
    def test_wipe_unknown(self):
        self.hold(lambda r:r["attestations"].update(caption_and_wipe_excluded=False),"E_PROVENANCE")
    def test_coverage(self):
        self.hold(lambda r:r.update(last_frame=19),"E_COVERAGE")
    def test_unknown_attestation(self):
        self.hold(lambda r:r["attestations"].update(actual_pixel_witnesses_verified_independently=False),"E_PROVENANCE")
    def test_stale_mask(self):
        self.hold(lambda r:r["samples"][1]["entity_witness"].update(mask_sha256=r["samples"][0]["entity_witness"]["mask_sha256"]),"E_STALE_MASK")
    def test_same_mask_overlap(self):
        self.hold(lambda r:r["samples"][1]["reference_witness"].update(mask_sha256=r["samples"][1]["entity_witness"]["mask_sha256"]),"E_STALE_MASK")
    def test_conflicting_frame(self):
        def edit(r):
            s=r["samples"][1];s["frame_sha256"]=r["samples"][0]["frame_sha256"]
            for key in ("entity_witness","reference_witness"):s[key]["frame_sha256"]=s["frame_sha256"]
        self.hold(edit,"E_FRAME_CONFLICT")
    def test_counterfactual(self):
        def edit(r):
            r["samples"][1]["camera_pose"]=r["samples"][0]["camera_pose"]
        self.hold(edit,"E_COUNTERFACTUAL")

if __name__=="__main__":
    unittest.main()

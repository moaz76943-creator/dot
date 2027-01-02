import unittest,copy,hashlib
from ass_endpoint import inspect

def h(s):return hashlib.sha256(s.encode()).hexdigest()

def fixture():
    # Invented 3.70s centisecond endpoint, 30fps. Ordinary double model
    # p=111 gives 3699.9999999999995 before truncation.
    return dict(event_id="sample",event_start_cs=350,event_end_cs=370,
      word_start_ms=3510,word_end_ms=3700,time_base=[1,30],frame_step_ticks=1,
      frames=[dict(pts=p,duration_ticks=1,active=105<=p<=111,alpha_sha256=h(str(p))) for p in range(104,114)],
      neighbors=[])

def got(r):return inspect(r,verified_event_alpha=True,verified_exact_asr=True,verified_neighbors=True)
class Tests(unittest.TestCase):
    def test_one_frame_proposal(self):
        r=got(fixture())
        self.assertEqual(r["status"],"BOUNDED_END_ADJUSTMENT_PROPOSAL_ONLY")
        self.assertEqual(r["ambiguous_endpoint_pts"],111);self.assertEqual(r["modeled_truncated_ms"],3699)
        self.assertEqual(r["proposed_end_cs"],369);self.assertEqual(r["display_coverage_end_ms"],[3700,1])
        self.assertEqual(r["intended_active_pts"],r["modeled_proposed_active_pts"])
        self.assertTrue(r["requires_independent_actual_after_alpha"]);self.assertFalse(r["edit_performed"]);self.assertFalse(r["overrides_actual_gate"])
    def test_missing_attestation(self):
        for kw in [{},{"verified_event_alpha":True,"verified_exact_asr":True},{"verified_event_alpha":1,"verified_exact_asr":True,"verified_neighbors":True}]:
            self.assertEqual(inspect(fixture(),**kw)["status"],"HOLD_ASS_ENDPOINT_EVIDENCE")
    def test_alpha_mismatch(self):
        r=fixture();r["frames"][7]["active"]=False
        self.assertIn("alpha does not match",got(r)["reason"])
    def test_observed_word_extends_beyond_display(self):
        r=fixture();r["word_end_ms"]=3701
        self.assertIn("word interval",got(r)["reason"])
    def test_word_start_too_early(self):
        r=fixture();r["word_start_ms"]=3499
        self.assertIn("word interval",got(r)["reason"])
    def test_missing_frame(self):
        r=fixture();r["frames"].pop(4)
        self.assertEqual(got(r)["status"],"HOLD_ASS_ENDPOINT_EVIDENCE")
    def test_duplicate_pts(self):
        r=fixture();r["frames"][3]["pts"]=r["frames"][2]["pts"]
        self.assertEqual(got(r)["status"],"HOLD_ASS_ENDPOINT_EVIDENCE")
    def test_wrong_duration(self):
        r=fixture();r["frames"][3]["duration_ticks"]=2
        self.assertEqual(got(r)["status"],"HOLD_ASS_ENDPOINT_EVIDENCE")
    def test_missing_alpha_digest(self):
        r=fixture();del r["frames"][2]["alpha_sha256"]
        self.assertEqual(got(r)["status"],"HOLD_ASS_ENDPOINT_EVIDENCE")
    def test_missing_asr(self):
        r=fixture();del r["word_end_ms"]
        self.assertEqual(got(r)["status"],"HOLD_ASS_ENDPOINT_EVIDENCE")
    def test_no_endpoint_error(self):
        r=fixture();r["event_end_cs"]=371;r["word_end_ms"]=3700
        self.assertIn("not one exact",got(r)["reason"])
    def test_adjacent_event_conflict(self):
        r=fixture();r["neighbors"]=[dict(start_cs=370,end_cs=400)]
        self.assertIn("adjacent",got(r)["reason"])
    def test_unrelated_neighbor(self):
        r=fixture();r["neighbors"]=[dict(start_cs=380,end_cs=400)]
        self.assertEqual(got(r)["status"],"BOUNDED_END_ADJUSTMENT_PROPOSAL_ONLY")
    def test_overlapping_neighbor(self):
        r=fixture();r["neighbors"]=[dict(start_cs=360,end_cs=410)]
        self.assertIn("overlaps",got(r)["reason"])
    def test_insufficient_window_before(self):
        r=fixture();r["frames"]=r["frames"][1:]
        self.assertIn("complete event window",got(r)["reason"])
    def test_insufficient_window_after(self):
        r=fixture();r["frames"]=r["frames"][:-2]
        self.assertIn("complete event window",got(r)["reason"])
    def test_invalid_timebase(self):
        r=fixture();r["time_base"]=[1,0]
        self.assertEqual(got(r)["status"],"HOLD_ASS_ENDPOINT_EVIDENCE")
    def test_non_bool_alpha(self):
        r=fixture();r["frames"][2]["active"]=1
        self.assertEqual(got(r)["status"],"HOLD_ASS_ENDPOINT_EVIDENCE")
    def test_shorter_than_centisecond_frame_loses_intended_sample(self):
        r=fixture();r["time_base"]=[1,120]
        r["frames"]=[dict(pts=p,duration_ticks=1,active=420<=p<=444,alpha_sha256=h(str(p))) for p in range(419,447)]
        self.assertIn("changes intended active frame set",got(r)["reason"])
    def test_no_mutation(self):
        r=fixture();c=copy.deepcopy(r);got(r);self.assertEqual(r,c)
if __name__=="__main__":unittest.main()

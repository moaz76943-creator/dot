import unittest
from unittest.mock import patch
from replay import replay,observed_reference,GOLDEN_SHA,GOLDEN_BLOB,GOLDEN_BYTES,OLD_KEY,CURRENT_KEY
from handoff import Held

class ActualReplay(unittest.TestCase):
    def test_public_golden_exact_actual_bytes(self):
        artifacts,actual=observed_reference()
        self.assertEqual(actual,{"sha256":GOLDEN_SHA,"git_blob":GOLDEN_BLOB,"bytes":GOLDEN_BYTES})
        self.assertEqual(artifacts[0]["sha256"],GOLDEN_SHA)
    def test_existing_not_new_media(self):
        r=replay(requested_scope="reference")
        self.assertEqual(r["identity_check"],"PASS_MECHANICAL_EXISTING_GOLDEN_MATCH")
        self.assertEqual(r["actual_artifact_kind"],"EXISTING_GOLDEN_ONLY")
        self.assertEqual(r["new_render_calls"],0)
        self.assertEqual(r["handoff_events_created"],0)
        self.assertEqual(r["reason"],"MISSING_AUTHENTICATED_ROLE_AND_LEDGER_EVIDENCE")
    def test_real_old_input_same_gold_bytes_held(self):
        self.assertNotEqual(OLD_KEY,CURRENT_KEY)
        r=replay(OLD_KEY)
        self.assertTrue(r["old_recipe_same_output"])
        self.assertEqual(r["reason"],"STALE_INPUT_KEY_DESPITE_IDENTICAL_OUTPUT")
    def test_reference_not_candidate_qa(self):
        r=replay()
        self.assertEqual(r["reason"],"REFERENCE_IS_NOT_FULL_CANDIDATE_QA")
        self.assertEqual(r["status"],"HOLD")
        self.assertFalse(r["launch_authorized"] or r["release_approved"] or r["publish"])
        self.assertEqual(r["source_clean_checks"],{"default":53,"native":54,"all_files_unchanged":True})
    def test_actual_c011_report_not_private_media(self):
        r=replay()
        self.assertEqual(r["C011"]["status"],"HOLD_PRETEXT_REQUIRED")
        self.assertFalse(r["C011"]["media_bytes_recomputed"])
    def test_absent_actual_bytes_fail_closed(self):
        with patch("replay.observed_reference",side_effect=Held("missing")):
            r=replay()
        self.assertEqual(r["status"],"HOLD")
        self.assertFalse(r["publish"])
    def test_invalid_request_fails(self):
        self.assertEqual(replay(requested_scope="../publish")["status"],"HOLD")

if __name__=="__main__":unittest.main()

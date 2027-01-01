"""Synthetic metadata receipts only; no provider installation or actual approval."""
import copy
import unittest
from tool_selector import select_tool,SelectorError

def fixture():
    return {"input_sha256":"a"*64,"settings_sha256":"b"*64,"width":1080,"height":1920,"fps":30,"frames":60}

def request(function="camera",capability="hero_framing",objective="quality"):
    return {"function":function,"capability":capability,"objective":objective,"fixture":fixture(),
            "max_wall_seconds":20,"max_peak_rss_mb":1024,"min_gain_percent":10}

def trusted():
    return {"baseline":"live-camera","candidate":"camera-framing-lab","function":"camera","capability":"hero_framing","fixture":fixture(),
            "source_sha256":"c"*64,"runtime_sha256":"d"*64,"baseline_wall_s":[10,11,12],"candidate_wall_s":[9,9.5,10],
            "candidate_peak_rss_mb":120,"quality":"better","actual_review":True,"mechanical_pass":True,"zero_sev0":True,
            "safety_review":True,"license_review":True,"cpu_only":True,"zero_cost":True}

class SelectorTests(unittest.TestCase):
    def test_existing_baseline_and_candidate_not_automatic(self):
        result=select_tool(request())
        self.assertEqual(result["preferred"]["id"],"live-camera")
        self.assertEqual(result["alternatives"][0]["decision"],"LAB_COMPARISON_NEEDED")
        self.assertFalse(result["execution_authorized"])
        self.assertFalse(result["production_activation"])
    def test_source_only_or_no_verified_provider_holds(self):
        r=select_tool(request("assets","solid_boolean"))
        self.assertEqual(r["status"],"HOLD_NO_VERIFIED_PROVIDER")
        self.assertEqual(r["alternatives"][0]["decision"],"HOLD_SOURCE_OR_RUNTIME_NOT_QUALIFIED")
        r=select_tool(request("compositing","scene_capture"))
        self.assertEqual(r["alternatives"][0]["id"],"hyperframes-hold")
        self.assertEqual(r["alternatives"][0]["decision"],"HOLD_SOURCE_OR_RUNTIME_NOT_QUALIFIED")
        p=select_tool(request("orchestration","publication"))
        self.assertFalse(p["publication_authorized"])
    def test_qualified_synthetic_comparison_still_not_permission(self):
        result=select_tool(request(),[trusted()])
        self.assertEqual(result["alternatives"][0]["decision"],"LAB_PROMOTION_REVIEW_REQUIRED")
        self.assertFalse(result["production_activation"])
    def test_receipt_fixture_and_compare_gates(self):
        receipt=trusted();receipt["fixture"]["frames"]=61
        self.assertEqual(select_tool(request(),[receipt])["alternatives"][0]["decision"],"HOLD_FIXTURE_MISMATCH")
        for gate in ("actual_review","zero_sev0","safety_review","license_review","cpu_only","zero_cost"):
            receipt=trusted();receipt[gate]=False
            self.assertEqual(select_tool(request(),[receipt])["alternatives"][0]["decision"],"HOLD_FAILED_EVIDENCE_GATE")
    def test_budget_quality_and_throughput(self):
        r=request();r["max_wall_seconds"]=5
        self.assertEqual(select_tool(r,[trusted()])["alternatives"][0]["decision"],"HOLD_BUDGET_EXCEEDED")
        c=trusted();c["quality"]="equal"
        self.assertEqual(select_tool(request(),[c])["alternatives"][0]["decision"],"HOLD_NO_REQUIRED_IMPROVEMENT")
        r=request(objective="throughput");r["min_gain_percent"]=20
        self.assertEqual(select_tool(r,[c])["alternatives"][0]["decision"],"HOLD_NO_REQUIRED_IMPROVEMENT")
        r["min_gain_percent"]=10
        self.assertEqual(select_tool(r,[c])["alternatives"][0]["decision"],"LAB_PROMOTION_REVIEW_REQUIRED")
    def test_request_cannot_inject_provider_or_receipts(self):
        for patch in ({"provider":"some-command"},{"caption":"arbitrary"},{"receipts":[trusted()]},{"capability":"../program"},{"max_wall_seconds":10**10000}):
            r=request();r.update(patch)
            with self.assertRaises(SelectorError):select_tool(r)
    def test_bad_or_ambiguous_trusted_row_rejected(self):
        with self.assertRaises(SelectorError):select_tool(request(),[trusted(),copy.deepcopy(trusted())])
        r=trusted();r["candidate_wall_s"]=[9.0]
        with self.assertRaises(SelectorError):select_tool(request(),[r])
        r=trusted();r["runtime_sha256"]="unverified"
        with self.assertRaises(SelectorError):select_tool(request(),[r])

if __name__=="__main__":
    unittest.main()

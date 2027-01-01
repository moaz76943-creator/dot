"""Hypothetical quote math only; no actual provider, credentials or authorized payment."""
import copy
import hashlib
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from hybrid_budget import ContractError, parse_payload, plan_batch


def h(x):return hashlib.sha256(x.encode()).hexdigest()


NOW="2027-01-02T00:00:00Z"
ISSUE="2027-01-01T00:00:00Z"
EXPIRE="2027-01-03T00:00:00Z"


def price(basis="gpu_hour"):
    base={"basis":basis,"rate_microusd":2_000_000,"setup_fee_microusd":10_000,
          "minimum_usage_microusd":0,"gpu_count":1,"billing_quantum_ms":1000,
          "setup_ms":20_000,"optimistic_runtime_ms":60_000,"worst_runtime_ms":100_000}
    if basis!="gpu_hour":
        base.update(gpu_count=0,setup_ms=0,optimistic_runtime_ms=None,worst_runtime_ms=None)
        if basis=="clip":base.update(rate_microusd=2_500_000,setup_fee_microusd=0,billing_quantum_ms=0)
        else:base.update(rate_microusd=250_000)
    return base


def model(basis="gpu_hour",frames=150,mode="text_video"):
    return {"id":"hypothetical-model","provider_id":"hypothetical-provider","revision_sha256":h("fixture revision"),
            "capability_evidence_sha256":h("fixture capabilities"),"rights_evidence_sha256":h("fixture rights"),
            "commercial_allowed":True,"seed_supported":True,"seed_min":0,"seed_max":32767,
            "price_quote_sha256":h("fixture quote"),
            "price_verified":True,"quote_issued_utc":ISSUE,"quote_expires_utc":EXPIRE,
            "all_charges_included":True,"capabilities":[{"mode":mode,"width":720,"height":1280,
                                                     "duration_frames":frames,"source_image_count":0 if mode=="text_video" else 1,
                                                     "pricing":price(basis)}]}


def assets():
    return [{"id":"prompt-A","sha256":h("fixture prompt"),"kind":"prompt","source_evidence_sha256":h("fixture prompt receipt"),
             "verified":True,"commercial_allowed":True},
            {"id":"image-A","sha256":h("fixture image"),"kind":"image","source_evidence_sha256":h("fixture image receipt"),
             "verified":True,"commercial_allowed":True}]


def request(frames=150,mode="text_video",retries=2):
    return {"scene_id":"scene-001","start_frame":60,"end_frame":60+frames,"scene_input_sha256":h("fixture scene closure"),
            "model_id":"hypothetical-model","mode":mode,"width":720,"height":1280,"seed":321,
            "prompt_id":"prompt-A","prompt_sha256":h("fixture prompt"),
            "assets":[] if mode=="text_video" else [{"id":"image-A","sha256":h("fixture image")}],
            "retry_limit":retries}


def batch(r=None,cap=500):
    return {"version":"0.1","batch_id":"hypothetical-batch","fps":30,"currency":"USD","cap_cents":cap,
            "max_retries_per_clip":2,"auto_refill":False,"approval_receipt_id":None,
            "requests":[request() if r is None else r]}


def plan(b=None,m=None,a=None,approvals=None):
    return plan_batch(batch() if b is None else b,trusted_models=[model() if m is None else m],
                      trusted_assets=assets() if a is None else a,
                      trusted_approval_receipts=[] if approvals is None else approvals,as_of_utc=NOW)


class TestDryRun(unittest.TestCase):
    def test_gpu_quote_setup_and_failed_retry_math(self):
        r=plan()
        self.assertEqual(r["optimistic_cents"],6)
        self.assertEqual(r["worst_cents"],24)
        self.assertEqual(r["requests"][0]["optimistic_attempt"]["billed_ms"],80_000)
        self.assertEqual(r["requests"][0]["worst_attempt"]["billed_ms"],120_000)
        self.assertEqual(r["requests"][0]["worst_attempt_count"],3)
        self.assertEqual(r["state"],"HOLD_NO_EXPLICIT_APPROVAL")
        self.assertFalse(r["dispatch_authorized"])
        self.assertEqual(r["provider_api_calls"],0)
        Path(__file__).with_name("example-report.json").write_text(json.dumps(r,indent=2)+"\n")

    def test_full_five_dollar_cap_and_overflow(self):
        b=batch(request(retries=1),cap=500)
        r=plan(b,model("clip"))
        self.assertEqual(r["optimistic_cents"],250)
        self.assertEqual(r["worst_cents"],500)
        self.assertEqual(r["remaining_cents_under_cap"],0)
        self.assertTrue(r["within_cap"])
        b["cap_cents"]=499
        r=plan(b,model("clip"))
        self.assertEqual(r["state"],"HOLD_WORST_CASE_CAP_EXCEEDED")
        self.assertFalse(r["within_cap"])
        self.assertEqual(r["remaining_cents_under_cap"],-1)

    def test_output_duration_rounding_and_minimum(self):
        b=batch(request(frames=45,retries=1))
        m=model("output_second",frames=45)
        r=plan(b,m)
        self.assertEqual(r["requests"][0]["optimistic_attempt"]["billed_ms"],2000)
        self.assertEqual((r["optimistic_cents"],r["worst_cents"]),(51,102))
        m["capabilities"][0]["pricing"]["minimum_usage_microusd"]=600_000
        self.assertEqual(plan(b,m)["optimistic_cents"],61)

    def test_retry_and_refill_rejected(self):
        for key,value in (("max_retries_per_clip",3),("auto_refill",True),("cap_cents",501)):
            b=batch();b[key]=value
            with self.assertRaises(ContractError):plan(b)
        b=batch(request(retries=3))
        with self.assertRaises(ContractError):plan(b)

    def test_unknown_rights_price_capability(self):
        for key,value in (("commercial_allowed",False),("price_verified",False),
                          ("all_charges_included",False),("seed_supported",False),
                          ("quote_expires_utc",NOW)):
            m=model();m[key]=value
            with self.assertRaises(ContractError):plan(m=m)
        m=model();m["capabilities"][0]["pricing"]["rate_microusd"]=None
        with self.assertRaises(ContractError):plan(m=m)
        b=batch();b["requests"][0]["model_id"]="unknown"
        with self.assertRaises(ContractError):plan(b)
        b=batch();b["requests"][0]["width"]=1080
        with self.assertRaises(ContractError):plan(b)

    def test_source_prompt_and_seed_bounds(self):
        b=batch(request(mode="image_video"));m=model(mode="image_video")
        self.assertTrue(plan(b,m)["within_cap"])
        b["requests"][0]["assets"][0]["sha256"]=h("wrong")
        with self.assertRaises(ContractError):plan(b,m)
        b=batch();b["requests"][0]["prompt_sha256"]=h("wrong prompt")
        with self.assertRaises(ContractError):plan(b)
        b=batch();b["requests"][0]["seed"]=True
        with self.assertRaises(ContractError):plan(b)
        b=batch();b["requests"][0]["seed"]=32768
        with self.assertRaises(ContractError):plan(b)
        b=batch(request(mode="image_video"));b["requests"][0]["assets"].append({"id":"image-A","sha256":h("fixture image")})
        with self.assertRaises(ContractError):plan(b,m)
        a=assets();a[1]["commercial_allowed"]=False
        with self.assertRaises(ContractError):plan(batch(request(mode="image_video")),m,a)

    def test_invalid_id_timeline_and_duplicate(self):
        b=batch();b["requests"][0]["scene_id"]="../unsafe"
        with self.assertRaises(ContractError):plan(b)
        b=batch();r=copy.deepcopy(b["requests"][0]);r["scene_id"]="scene-002";r["start_frame"]=200;r["end_frame"]=350
        b["requests"].append(r)
        with self.assertRaisesRegex(ContractError,"overlapping"):plan(b)
        r["start_frame"]=210;r["end_frame"]=360
        with self.assertRaisesRegex(ContractError,"duplicate inferred"):plan(b)
        r["seed"]=322
        self.assertEqual(len(plan(b)["requests"]),2)

    def test_approval_scope_no_call_guarantee(self):
        b=batch();intent=plan(b)["batch_intent_sha256"]
        b["approval_receipt_id"]="hypothetical-approval-fixture"
        a={"id":"hypothetical-approval-fixture","intent_sha256":intent,"currency":"USD","max_cents":500,
           "owner_approved":True,"signature_verified":True,"approval_evidence_sha256":h("synthetic approval evidence"),
           "issued_utc":ISSUE,"expires_utc":EXPIRE}
        with patch("socket.create_connection") as network, patch("subprocess.run") as process:
            r=plan(b,approvals=[a])
            network.assert_not_called();process.assert_not_called()
        self.assertEqual(r["state"],"APPROVAL_REFERENCE_MATCHED_DRY_RUN_ONLY")
        self.assertFalse(r["dispatch_authorized"])
        self.assertFalse(r["gpu_execution"])
        self.assertEqual(r["actual_spend_cents"],0)
        self.assertEqual(r["provider_api_calls"],0)
        a["signature_verified"]=False
        self.assertEqual(plan(b,approvals=[a])["state"],"HOLD_APPROVAL_SCOPE_SIGNATURE_OR_TIME_MISMATCH")
        a["signature_verified"]=True;a["intent_sha256"]=h("different batch")
        self.assertEqual(plan(b,approvals=[a])["state"],"HOLD_APPROVAL_SCOPE_SIGNATURE_OR_TIME_MISMATCH")
        self.assertEqual(plan(b)["state"],"HOLD_APPROVAL_NOT_VERIFIED")

    def test_quote_and_approval_digest_changes_with_scope(self):
        b=batch();old=plan(b)["batch_intent_sha256"]
        b["requests"][0]["seed"]=999
        self.assertNotEqual(plan(b)["batch_intent_sha256"],old)
        m=model();m["price_quote_sha256"]=h("changed quote")
        self.assertNotEqual(plan(m=m)["batch_intent_sha256"],old)

    def test_bounded_payload_and_invalid_urls(self):
        for payload in ('{"a":NaN}','{"a":1,"a":2}'," "*((1<<20)+1)):
            with self.assertRaises(ContractError):parse_payload(payload)
        m=model();m["provider_id"]="https://example.invalid"
        with self.assertRaises(ContractError):plan(m=m)
        p=batch();p["api_key"]="not permitted even as field"
        with self.assertRaises(ContractError):plan(p)


if __name__=="__main__":unittest.main()

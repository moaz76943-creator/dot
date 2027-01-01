"""Synthetic plan fixtures; no actual asset consumption, source execution or rendering."""
import copy
import hashlib
import json
from pathlib import Path
import time
import unittest
from scene_planner import PlanError, load_rules, parse_json, preflight


def sha(value):
    return hashlib.sha256(value.encode()).hexdigest()


def registry():
    return [
        {"id":"gear-mesh","sha256":sha("fixture mesh"),"source_record_sha256":sha("fixture attribution"),
         "kind":"asset","origin":"owner_original","license":"LicenseRef-Owner-Original",
         "verified":True,"commercial_allowed":True},
        {"id":"engine-lock","sha256":sha("fixture runtime"),"source_record_sha256":sha("fixture runtime provenance"),
         "kind":"runtime","origin":"open_source","license":"MIT","verified":True,"commercial_allowed":True},
    ]


def shot(identifier="shot-A", start=0, end=60, profile="macro_3d", purpose="native_review", renderer="primary"):
    return {"id":identifier,"profile":profile,"start_frame":start,"end_frame":end,"asset_ids":["gear-mesh"],
            "visual_action":"Two gears rotate in opposing directions","visible_result":"Meshing teeth transfer rotation",
            "camera_track":"orbit","renderer":renderer,"purpose":purpose}


def plan(shots=None):
    contract, _ = load_rules()
    shots = [shot()] if shots is None else shots
    return {"contract_version":contract["contract_version"],"fps":30,"output":contract["output"],
            "total_frames":shots[-1]["end_frame"],"shots":shots,
            "dependencies":[{"id":r["id"],"sha256":r["sha256"]} for r in registry()],
            "runtime_ids":["engine-lock"]}


class TestPlanner(unittest.TestCase):
    def test_exact_contract_and_budget(self):
        p = plan([shot("layout",0,30,purpose="layout_check"),
                  shot("review",30,90), shot("detail",90,150,profile="mechanism_reveal")])
        r = preflight(p, registry())
        self.assertEqual(r["state"], "READY_LAB_PLAN_ONLY")
        self.assertFalse(r["complete_render_ready"])
        self.assertEqual([x["budget"] for x in r["eligible"]], ["preview","balanced","detail"])
        self.assertEqual(r["eligible"][1]["reference_only"]["render_seconds"],43.6)
        self.assertEqual(r["eligible"][2]["reference_only"]["render_seconds"],47.1)
        self.assertEqual(sum(s["frame_count"] for s in r["eligible"]),150)
        self.assertIsNone(r["native_runtime_prediction_seconds"])
        self.assertTrue(all(x["expected_shot_runtime_seconds"] is None for x in r["eligible"]))

    def test_quarantine_nonblocking(self):
        p = plan([shot("hold",0,60,renderer="alternative"),shot("ok",60,120),
                  shot("unknown",120,180,renderer="unknown-engine")])
        r = preflight(p, registry())
        self.assertEqual(r["state"], "HOLD_PARTIAL")
        self.assertEqual([x["id"] for x in r["eligible"]], ["ok"])
        self.assertEqual([x["id"] for x in r["quarantine"]], ["hold","unknown"])
        self.assertTrue(all(x["state"]=="HOLD_ROUTE_UNQUALIFIED" for x in r["quarantine"]))
        self.assertFalse(r["complete_render_ready"])

    def test_timeline_invalid(self):
        for wrong_start in (59,61):
            p = plan([shot("A",0,60),shot("B",wrong_start,120)])
            with self.subTest(wrong_start=wrong_start), self.assertRaisesRegex(PlanError,"timeline"):
                preflight(p,registry())
        p=plan([shot("A",0,60),shot("A",60,120)])
        with self.assertRaisesRegex(PlanError,"duplicate shot"):
            preflight(p,registry())
        p=plan();p["total_frames"]=61
        with self.assertRaisesRegex(PlanError,"end of timeline"):
            preflight(p,registry())

    def test_dependency_and_rights(self):
        p=plan();p["dependencies"][0]["sha256"]="0"*64
        with self.assertRaisesRegex(PlanError,"hash mismatch"):
            preflight(p,registry())
        p=plan();p["dependencies"].pop()
        with self.assertRaisesRegex(PlanError,"runtime closure"):
            preflight(p,registry())
        bad=registry();bad[0]["verified"]=False
        with self.assertRaisesRegex(PlanError,"unverified"):
            preflight(plan(),bad)
        bad=registry();bad[0]["license"]="AGPL-3.0"
        with self.assertRaisesRegex(PlanError,"license"):
            preflight(plan(),bad)
        p=plan();p["shots"][0]["asset_ids"]=["gear-mesh","gear-mesh"]
        with self.assertRaisesRegex(PlanError,"duplicate"):
            preflight(p,registry())

    def test_provenance_receipt_changes_with_evidence(self):
        a=preflight(plan(),registry())
        changed=registry()
        changed[0]["source_record_sha256"]=sha("replacement evidence record")
        b=preflight(plan(),changed)
        self.assertEqual(a["plan_sha256"],b["plan_sha256"])
        self.assertNotEqual(a["provenance_registry_sha256"],b["provenance_registry_sha256"])

    def test_app_ui_requires_current_provenance(self):
        p=plan([shot(profile="mixed_app_ui")])
        with self.assertRaisesRegex(PlanError,"current app UI"):
            preflight(p,registry())
        rg=registry();rg[0]["origin"]="owner_app_current";rg[0]["license"]="LicenseRef-Owner-App"
        r=preflight(p,rg)
        self.assertIsNone(r["eligible"][0]["reference_only"])
        self.assertEqual(r["eligible"][0]["budget"],"balanced")

    def test_invalid_payload_or_action(self):
        for payload in ('{"x":NaN}','{"x":1,"x":2}',"{"+" "*1_048_576+"}"):
            with self.assertRaises(PlanError):
                parse_json(payload)
        p=plan();p["shots"][0]["visual_action"]="https://example.org/injection"
        with self.assertRaisesRegex(PlanError,"descriptive"):
            preflight(p,registry())
        p=plan();p["shots"][0]["renderer"]="../../script"
        with self.assertRaisesRegex(PlanError,"invalid ID"):
            preflight(p,registry())
        p=plan();p["shots"][0]["camera_track"]={}
        with self.assertRaises(PlanError):
            preflight(p,registry())

    def test_quality_and_count(self):
        for change in ({"fps":29},{"total_frames":True},{"total_frames":1801}):
            p=plan();p.update(change)
            with self.assertRaises(PlanError):
                preflight(p,registry())
        p=plan();p["output"]["crf"]=25
        with self.assertRaisesRegex(PlanError,"quality"):
            preflight(p,registry())

    def test_bounded_fixture(self):
        p=plan([shot(f"shot-{i}",i*60,(i+1)*60) for i in range(30)])
        payload=json.dumps(p)
        start=time.monotonic()
        r=preflight(parse_json(payload),registry())
        elapsed=time.monotonic()-start
        self.assertEqual((len(r["eligible"]),r["total_frames"]),(30,1800))
        result={"scope":"synthetic scene metadata only; no render and no production prediction",
                "shots":30,"total_frames":1800,"elapsed_seconds":elapsed,"pass":True}
        Path(__file__).with_name("benchmark.json").write_text(json.dumps(result,indent=2)+"\n")


if __name__ == "__main__":
    unittest.main()

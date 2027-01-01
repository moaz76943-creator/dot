"""Low-cost deterministic silent RGB fixture only; no real video generation."""
import concurrent.futures
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from receipt_adapter import Held, ProofStore, adapt_plan, request_key
from raw_pipe import encode


def h(s):return hashlib.sha256(s.encode()).hexdigest()


SPEC={"width":64,"height":96,"fps":30,"frames":6,"codec":"h264","pix_fmt":"yuv420p",
      "crf":18,"preset":"medium","stage":"fixture"}
QUAL={"renderer":"primary","clock_mode":"shot_local","frame_origin":0,"seed":42,
      "scene_state_sha256":h("fixture state"),"closure_evidence_sha256":h("fixture closure review"),
      "timing_evidence_sha256":h("fixture local timing attestation"),"independent_local_clock":True}


class TestAdapter(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix="dot-receipt-")
        self.root=Path(self.temp.name).resolve()
        self.src=self.root/"source";self.src.mkdir()
        self.cache=self.root/"cache";self.cache.mkdir()
        self.proofs=self.root/"proofs";self.proofs.mkdir()
        for name,value in (("scene.json","fixture scene"),("texture.bin","fixture texture"),
                           ("runtime.lock","fixture runtime digest closure")):
            (self.src/name).write_text(value)
        self.store=ProofStore(self.cache,self.proofs)
        self.calls=0

    def tearDown(self):self.temp.cleanup()

    def key(self,qual=None,spec=None,complete=True):
        return request_key(self.src,dependencies=["scene.json","texture.bin"],runtime_files=["runtime.lock"],
                           spec=spec or SPEC,qualifiers=qual or QUAL,declared_complete=complete)

    def render(self,path):
        self.calls+=1
        frames=(bytes((x+i*3)%256 for x in range(SPEC["width"]*SPEC["height"]*3))
                for i in range(SPEC["frames"]))
        encode(path,SPEC,frames)

    def plan(self,keys):
        tasks=[]
        for i,key in enumerate(keys):
            tasks.append({"id":f"shot-{i}","start_frame":i*6,"end_frame":(i+1)*6,
                          "deps":[],"renderer":"primary","input_sha256":key,
                          "cost":{"seconds":1,"evidence_sha256":h("synthetic cost"),"scope":"observed_fixture"},
                          "resources":{"workers":1,"cpu":1,"browser":0,"memory_mb":128,"expensive":0}})
        return {"fps":30,"total_frames":len(keys)*6,"tasks":tasks,
                "budget":{"workers":2,"cpu":2,"browser":1,"memory_mb":512,"expensive":1},
                "active":[],"external_active":[],"cache_receipts":[],"verified_outputs":{}}

    def test_keys_are_full_content_and_qualifier_specific(self):
        base=self.key()[0]
        self.assertNotEqual(base,self.key(qual=dict(QUAL,seed=43))[0])
        self.assertNotEqual(base,self.key(qual=dict(QUAL,scene_state_sha256=h("different dependencies")))[0])
        self.assertNotEqual(base,self.key(spec=dict(SPEC,crf=20))[0])
        self.assertNotEqual(base,self.key(qual=dict(QUAL,clock_mode="absolute",frame_origin=6,
                                                  independent_local_clock=False))[0])
        (self.src/"texture.bin").write_text("new material")
        self.assertNotEqual(base,self.key()[0])
        before=self.key()[0]
        (self.src/"runtime.lock").write_text("changed runtime")
        self.assertNotEqual(before,self.key()[0])

    def test_unqualified_or_incomplete_rejected(self):
        for q in (dict(QUAL,renderer="alternative"),dict(QUAL,independent_local_clock=False)):
            with self.assertRaises(Held):self.key(qual=q)
        with self.assertRaises(ValueError):self.key(complete=False)

    def test_concurrent_cold_single_flight_resume_and_hit(self):
        with concurrent.futures.ThreadPoolExecutor(2) as pool:
            outcomes=list(pool.map(lambda _:self.store.resolve(self.key,self.render),range(2)))
        states=[x["state"] for x in outcomes]
        self.assertCountEqual(states,["RENDERED_AND_VERIFIED","VERIFIED_CACHE"])
        self.assertEqual(self.calls,1)
        self.assertEqual(outcomes[0]["proof"],outcomes[1]["proof"])
        resumed=ProofStore(self.cache,self.proofs)
        hit=resumed.resolve(self.key,self.render)
        self.assertEqual(hit["state"],"VERIFIED_CACHE")
        self.assertEqual(self.calls,1)
        cold=next(x for x in outcomes if x["state"]=="RENDERED_AND_VERIFIED")
        contested=next(x for x in outcomes if x["state"]=="VERIFIED_CACHE")
        report={"scope":"64x96 six-frame silent fixture, one actual encode; not native/browser throughput",
                "cold_seconds":cold["seconds"],"contested_hit_seconds":contested["seconds"],
                "subsequent_verified_hit_seconds":hit["seconds"],"actual_render_calls":self.calls,
                "output_sha256":hit["proof"]["output_sha256"],"bytes":hit["proof"]["bytes"],
                "cache_receipt_sha256":hit["proof"]["receipt_sha256"],"proof_roundtrip_exact":True}
        Path(__file__).with_name("benchmark.json").write_text(json.dumps(report,indent=2)+"\n")

    def test_plan_preserves_timeline_and_proof_gates(self):
        key,_=self.key()
        p=self.plan([key,key])
        bindings={"shot-0":self.key,"shot-1":self.key}
        cold=adapt_plan(p,bindings,self.store)
        self.assertEqual(cold["optimizer"]["ready_now_candidates"],["shot-0"])
        self.assertEqual(cold["receipt_gates"][1]["state"],"WAIT_SINGLE_FLIGHT_OWNER")
        self.store.resolve(self.key,self.render)
        warm=adapt_plan(p,bindings,self.store)
        self.assertEqual([r["state"] for r in warm["optimizer"]["timeline"]],["REUSE_VERIFIED"]*2)
        self.assertEqual(warm["optimizer"]["projected_makespan_seconds"],0)
        self.assertEqual(warm["optimizer"]["assembly_order"],[
            {"id":"shot-0","start_frame":0,"end_frame":6},{"id":"shot-1","start_frame":6,"end_frame":12}])
        self.assertFalse(warm["launch_authorized"])
        self.assertEqual(p["cache_receipts"],[])

    def test_tampered_receipt_holds_without_rerender(self):
        key,_=self.key()
        self.store.resolve(self.key,self.render)
        r=self.cache/key/"receipt.json"
        data=json.loads(r.read_text());data["metadata"]["width"]=65;r.write_text(json.dumps(data))
        self.assertEqual(self.store.resolve(self.key,self.render)["state"],"HOLD_RECEIPT_OR_OUTPUT_TAMPERED")
        self.assertEqual(self.calls,1)
        p=adapt_plan(self.plan([key]),{"shot-0":self.key},self.store)
        self.assertEqual(p["receipt_gates"][0]["state"],"HOLD_RECEIPT_OR_OUTPUT_TAMPERED")
        self.assertEqual(p["optimizer"]["ready_now_candidates"],[])

    def test_tampered_active_preserved_but_not_usable(self):
        key,_=self.key()
        self.store.resolve(self.key,self.render)
        r=self.cache/key/"receipt.json"
        data=json.loads(r.read_text());data["metadata"]["fps"]="1";r.write_text(json.dumps(data))
        different=lambda:self.key(qual=dict(QUAL,seed=99))
        p=self.plan([key,different()[0]])
        p["tasks"][1]["deps"]=["shot-0"]
        p["active"]=[{"id":"shot-0","input_sha256":key,"remaining_seconds":1,
                      "resources":p["tasks"][0]["resources"]}]
        result=adapt_plan(p,{"shot-0":self.key,"shot-1":different},self.store)
        self.assertEqual(result["optimizer"]["timeline"][0]["state"],"CONTINUE_EXISTING")
        self.assertFalse(result["optimizer"]["timeline"][0]["usable_forecast_output"])
        self.assertEqual(result["optimizer"]["ready_now_candidates"],[])
        self.assertEqual(result["receipt_gates"][0]["state"],"HOLD_RECEIPT_OR_OUTPUT_TAMPERED")
        self.assertIn("HOLD_DEPENDENCY",[x["reason"] for x in result["optimizer"]["hold"]])

    def test_missing_independent_proof_or_output_changed(self):
        key,_=self.key()
        self.store.resolve(self.key,self.render)
        proof=self.proofs/(key+".json");stored=proof.read_bytes();proof.unlink()
        self.assertEqual(self.store.resolve(self.key,self.render)["state"],"HOLD_INCOMPLETE_OR_UNVERIFIED_OBJECT")
        proof.write_bytes(stored)
        (self.cache/key/"shot.mp4").write_bytes(b"changed video")
        self.assertEqual(self.store.resolve(self.key,self.render)["state"],"HOLD_RECEIPT_OR_OUTPUT_TAMPERED")
        self.assertEqual(self.calls,1)

    def test_differing_clock_offsets_not_collapsed(self):
        qa=dict(QUAL,clock_mode="absolute",frame_origin=0,independent_local_clock=False)
        qb=dict(qa,frame_origin=6)
        a=lambda:self.key(qual=qa);b=lambda:self.key(qual=qb)
        p=self.plan([a()[0],b()[0]])
        r=adapt_plan(p,{"shot-0":a,"shot-1":b},self.store)
        self.assertEqual([g["state"] for g in r["receipt_gates"]],["COLD_OWNER_OR_CONTINUATION"]*2)
        self.assertCountEqual(r["optimizer"]["ready_now_candidates"],["shot-0","shot-1"])
        p["tasks"][1]["input_sha256"]=a()[0]
        with self.assertRaisesRegex(Held,"ABSOLUTE_CLOCK"):
            adapt_plan(p,{"shot-0":a,"shot-1":a},self.store)

    def test_unqualified_nonblocking_and_false_receipt(self):
        key,_=self.key()
        p=self.plan([key,key]);p["tasks"][1]["renderer"]="alternative"
        r=adapt_plan(p,{"shot-0":self.key},self.store)
        self.assertEqual(r["optimizer"]["ready_now_candidates"],["shot-0"])
        self.assertTrue(any(g["state"]=="HOLD_UNQUALIFIED_ROUTE" for g in r["receipt_gates"]))
        p["cache_receipts"]=[{"id":"shot-0","input_sha256":key,"output_sha256":h("fake")}]
        p["verified_outputs"]={"shot-0":h("fake")}
        with self.assertRaises(Held):adapt_plan(p,{"shot-0":self.key},self.store)


if __name__=="__main__":unittest.main()

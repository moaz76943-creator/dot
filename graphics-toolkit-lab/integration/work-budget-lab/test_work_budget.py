"""Synthetic deterministic tasks only, no renderer or arbitrary command execution."""
import copy
import hashlib
import json
from pathlib import Path
import time
import unittest
from work_budget import PlanError, optimize, loads, RES


def h(s):return hashlib.sha256(s.encode()).hexdigest()


def resource(expensive=0,cpu=1,browser=0,memory_mb=128):
    return dict(workers=1,cpu=cpu,browser=browser,memory_mb=memory_mb,expensive=expensive)


def task(name,index,duration=2,deps=None,route="primary",req=None):
    return {"id":name,"start_frame":index*60,"end_frame":(index+1)*60,
            "deps":deps or [],"renderer":route,"input_sha256":h("input "+name),
            "cost":None if duration is None else {"seconds":duration,"evidence_sha256":h("synthetic "+name),
                                                "scope":"observed_fixture"},
            "resources":req or resource()}


def plan(tasks,workers=2):
    return {"fps":30,"total_frames":len(tasks)*60,"tasks":tasks,
            "budget":{"workers":workers,"cpu":4,"browser":2,"memory_mb":512,"expensive":1},
            "active":[],"external_active":[],"cache_receipts":[],"verified_outputs":{}}


def with_cache(p,name,matching=True,good_output=True):
    t=next(t for t in p["tasks"] if t["id"]==name)
    p["cache_receipts"].append({"id":name,"input_sha256":t["input_sha256"] if matching else h("old"),
                                "output_sha256":h("output "+name)})
    p["verified_outputs"][name]=h("output "+name) if good_output else h("unmatched")


def assert_capacity(case,result,budget):
    rows=[r for r in result["timeline"] if r["state"]!="REUSE_VERIFIED"]
    for start in sorted({r["start"] for r in rows}):
        active=[r for r in rows if r["start"]<=start and (r["end"] is None or start<r["end"])]
        for k in RES:case.assertLessEqual(sum(r["resources"][k] for r in active),budget[k],k)


class TestBudget(unittest.TestCase):
    def test_critical_path_budget_and_comparison(self):
        tasks=[task("A",0,4,req=resource(1,2,1,256)),task("B",1,3),
               task("C",2,2,["A"],req=resource(1,2,1,256)),task("D",3,2),
               task("E",4,1,["B","D"])]
        seq=optimize(plan(tasks,1));parallel=optimize(plan(tasks,2))
        self.assertEqual(seq["projected_makespan_seconds"],12)
        self.assertLess(parallel["projected_makespan_seconds"],12)
        assert_capacity(self,parallel,plan(tasks)["budget"])
        by={x["id"]:x for x in parallel["timeline"]}
        self.assertGreaterEqual(by["C"]["start"],by["A"]["end"])
        self.assertGreaterEqual(by["E"]["start"],max(by["B"]["end"],by["D"]["end"]))
        self.assertEqual([s["id"] for s in parallel["assembly_order"]],["A","B","C","D","E"])
        self.assertFalse(parallel["launch_authorized"])
        start=time.monotonic()
        for _ in range(200):
            self.assertEqual(optimize(plan(tasks,2)),parallel)
        elapsed=time.monotonic()-start
        result={"scope":"synthetic cost-plan forecast only; not measured render performance",
                "sequential_projected_seconds":seq["projected_makespan_seconds"],
                "bounded_projected_seconds":parallel["projected_makespan_seconds"],
                "deterministic_replans":200,"planner_elapsed_seconds":elapsed,
                "capacity_pass":True,"actual_renderer_seconds":None}
        Path(__file__).with_name("benchmark.json").write_text(json.dumps(result,indent=2)+"\n")

    def test_cache_exact_verified_only(self):
        p=plan([task("A",0,None),task("B",1),task("C",2),task("D",3,2,["A"])])
        with_cache(p,"A")
        with_cache(p,"B",matching=False)
        with_cache(p,"C",good_output=False)
        r=optimize(p)
        by={x["id"]:x for x in r["timeline"]}
        self.assertEqual(by["A"]["state"],"REUSE_VERIFIED")
        self.assertEqual(by["A"]["start"],by["A"]["end"])
        self.assertEqual(r["cache_rejected"],["B","C"])
        self.assertEqual(by["B"]["state"],"PROJECTED_RENDER")
        self.assertEqual(by["C"]["state"],"PROJECTED_RENDER")
        self.assertIn("A",r["unknown_measurements"])

    def test_holds_nonblocking(self):
        p=plan([task("A",0,route="alternative"),task("B",1,2,["A"]),
                task("C",2,2),task("D",3,None),task("E",4,req=resource(cpu=9))])
        r=optimize(p)
        self.assertEqual(r["state"],"HOLD_PARTIAL")
        self.assertIsNone(r["projected_makespan_seconds"])
        self.assertEqual(r["ready_now_candidates"],["C"])
        self.assertEqual([x["reason"] for x in r["hold"]],
                         ["HOLD_ROUTE_UNQUALIFIED","HOLD_DEPENDENCY","HOLD_COST_UNKNOWN","HOLD_RESOURCE_REQUIREMENT_EXCEEDS_BUDGET"])

    def test_resume_existing_and_expense_limit(self):
        p=plan([task("A",0,4,req=resource(1,2,1,256)),task("B",1,2,req=resource(1,2,1,256)),
                task("C",2,1),task("D",3,1,["A"])])
        p["active"]=[{"id":"A","input_sha256":p["tasks"][0]["input_sha256"],"remaining_seconds":3,
                      "resources":p["tasks"][0]["resources"]}]
        r=optimize(p);by={x["id"]:x for x in r["timeline"]}
        self.assertEqual(len(by),len(r["timeline"]))
        self.assertEqual(by["A"]["state"],"CONTINUE_EXISTING")
        self.assertNotIn("A",r["ready_now_candidates"])
        self.assertGreaterEqual(by["B"]["start"],3)
        self.assertGreaterEqual(by["D"]["start"],3)
        self.assertIn("C",r["ready_now_candidates"])
        assert_capacity(self,r,p["budget"])

    def test_active_stale_no_duplicate(self):
        p=plan([task("A",0,req=resource(1,2,1,256)),task("B",1,2,["A"]),task("C",2)])
        p["active"]=[{"id":"A","input_sha256":h("stale input"),"remaining_seconds":1,
                      "resources":p["tasks"][0]["resources"]}]
        r=optimize(p)
        self.assertEqual(sum(x["id"]=="A" for x in r["timeline"]),1)
        self.assertEqual(r["timeline"][0]["state"],"CONTINUE_EXISTING")
        self.assertFalse(r["timeline"][0]["usable_forecast_output"])
        self.assertEqual(r["hold"][0]["reason"],"HOLD_ACTIVE_INPUT_CHANGED_WAIT_EXISTING")
        self.assertIn("C",r["ready_now_candidates"])

    def test_unknown_active_release_continues_other_work(self):
        p=plan([task("A",0,req=resource(1,2,1,256)),task("B",1,req=resource(1,2,1,256)),
                task("C",2)])
        p["active"]=[{"id":"A","input_sha256":p["tasks"][0]["input_sha256"],"remaining_seconds":None,
                      "resources":p["tasks"][0]["resources"]}]
        r=optimize(p)
        self.assertEqual(r["timeline"][0]["end"],None)
        self.assertIn("C",r["ready_now_candidates"])
        self.assertNotIn("B",r["ready_now_candidates"])
        self.assertIn("HOLD_WAIT_RESOURCE_OR_UNKNOWN_ACTIVE",[x["reason"] for x in r["hold"]])
        assert_capacity(self,r,p["budget"])

    def test_external_shared_reservation(self):
        p=plan([task("A",0,req=resource(1,2,1,256)),task("B",1,1)])
        p["external_active"]=[{"id":"another-batch","remaining_seconds":3,
                                "resources":resource(1,2,1,256)}]
        r=optimize(p)
        by={x["id"]:x for x in r["timeline"]}
        self.assertEqual(by["another-batch"]["state"],"PRESERVE_EXTERNAL")
        self.assertEqual(r["ready_now_candidates"],["B"])
        self.assertEqual(by["A"]["start"],3)
        self.assertEqual(r["projected_makespan_seconds"],5)
        assert_capacity(self,r,p["budget"])
        # Independent work can finish before a slowly releasing external worker.
        p=plan([task("A",0,1)])
        p["external_active"]=[{"id":"another-batch","remaining_seconds":20,"resources":resource()}]
        self.assertEqual(optimize(p)["projected_makespan_seconds"],1)

    def test_invalid_cycle_and_clock(self):
        for p in (plan([task("A",0,2,["B"]),task("B",1,2,["A"])]),
                  plan([task("A",0),task("B",2)]),
                  plan([task("A",0,2,["missing"])])):
            with self.assertRaises(PlanError):optimize(p)
        p=plan([task("A",0)]);p["tasks"][0]["cost"]["seconds"]=float("nan")
        with self.assertRaises(PlanError):optimize(p)
        with self.assertRaises(PlanError):loads('{"x":NaN}')

    def test_overcommitted_existing_work_preserved(self):
        p=plan([task("A",0,req=resource(1,4,1,512)),task("B",1)])
        p["budget"]["cpu"]=2
        p["active"]=[{"id":"A","input_sha256":p["tasks"][0]["input_sha256"],"remaining_seconds":2,
                      "resources":p["tasks"][0]["resources"]}]
        r=optimize(p)
        by={x["id"]:x for x in r["timeline"]}
        self.assertEqual(by["A"]["state"],"CONTINUE_EXISTING")
        self.assertGreaterEqual(by["B"]["start"],2)
        self.assertEqual(r["ready_now_candidates"],[])


if __name__=="__main__":
    unittest.main()

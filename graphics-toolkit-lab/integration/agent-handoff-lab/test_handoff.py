import copy
import unittest
from handoff import CHECKS, binding, digest, evaluate, plan_identity, loads, Held

def H(s):return digest({"test":s})

class HandoffTests(unittest.TestCase):
    def setUp(self):
        self.p={"job":"job1","topic":"water","fixture":"scene1","lane":"lab",
                "scope":"synthetic","manager":"root","worker":"worker1","verifier":"reviewer1",
                "input_sha":H("input"),"attempt":1,"lease_sha":H("lease")}
        self.identity=plan_identity(self.p);self.bind=binding(self.p,self.identity)
        self.res=[{k:self.p[k] for k in ("job","topic","fixture","lane","input_sha","attempt","lease_sha")}
                  |{"plan_sha":self.identity,"state":"reserved"}]
        self.art=[{"id":"raw","bytes":100,"sha256":H("actual output")}]
        self.mh=digest(self.art)
        self.checks=[self.bind|{"verifier":"reviewer1","manifest_sha":self.mh,
                                "check":c,"result":"PASS","measured":True,"measurement_sha":H(c)}
                     for c in CHECKS[self.p["scope"]]]
        self.obs={"observer":"reviewer1","artifacts":copy.deepcopy(self.art),"checks":self.checks}
        self.ev=[self.bind|{"stage":"implement","actor":"worker1","result":"IMPLEMENTED","artifacts":self.art},
                 self.bind|{"stage":"verify","actor":"reviewer1","manifest_sha":self.mh,
                            "receipts":[digest(x) for x in self.checks]},
                 self.bind|{"stage":"decide","actor":"root","manifest_sha":self.mh,"decision":"REVIEW_ACCEPTED"}]

    def run_gate(self,events=None):
        return evaluate(self.p,self.ev if events is None else events,self.res,self.obs)
    def hold(self,events=None):
        self.assertEqual(self.run_gate(events)["status"],"HOLD")

    def test_sequence_and_never_publish(self):
        for n,status in enumerate(("PLAN_READY","IMPLEMENTED","VERIFIED_REVIEW_ONLY","REVIEW_ACCEPTED")):
            r=self.run_gate(self.ev[:n]);self.assertEqual(r["status"],status)
            self.assertFalse(r["publish"]);self.assertFalse(r["launch_authorized"])
            self.assertFalse(r["release_approved"])
    def test_duplicate_topic_holds_only_affected_job(self):
        r=dict(self.res[0],job="other",fixture="other",lane="another")
        self.res.append(r);self.hold()
        self.res[-1]=dict(r,topic="other-topic")
        self.assertEqual(self.run_gate()["status"],"REVIEW_ACCEPTED")
    def test_resume_same_job_not_new_launch(self):
        self.res[0]["state"]="working";self.hold([])
        self.assertEqual(self.run_gate(self.ev[:1])["status"],"IMPLEMENTED")
        self.assertFalse(self.run_gate()["launch_authorized"])
    def test_stale_attempt_or_lease(self):
        self.ev[1]["attempt"]=2;self.hold()
        self.ev[1]["attempt"]=1;self.ev[1]["lease_sha"]=H("stale");self.hold()
    def test_wrong_role(self):
        self.ev[1]["actor"]="worker1";self.hold()
    def test_bad_digest(self):
        self.obs["artifacts"][0]["sha256"]=H("other bytes");self.hold()
    def test_fake_receipt_and_missing_qa(self):
        self.ev[1]["receipts"][0]=H("fabricated");self.hold()
        self.ev[1]["receipts"]=[digest(x) for x in self.checks]
        self.obs["checks"].pop();self.hold()
    def test_qa_failed(self):
        self.checks[0]["result"]="FAIL";self.ev[1]["receipts"]=[digest(x) for x in self.checks];self.hold()
    def test_unmeasured(self):
        self.checks[0]["measured"]=False;self.ev[1]["receipts"]=[digest(x) for x in self.checks];self.hold()
    def test_no_path_or_publish_payload(self):
        self.art[0]["id"]="../escape";self.hold()
        self.art[0]["id"]="raw";self.ev[2]["decision"]="PUBLISH";self.hold()
    def test_invalid_input(self):
        with self.assertRaises(Held):loads('{"x":1,"x":2}')
        with self.assertRaises(Held):loads('{"x":NaN}')
        self.res=[];self.hold()
    def test_scope_mismatch(self):
        self.checks[0]["scope"]="reference";self.hold()
    def test_completed_without_history_holds(self):
        self.res[0]["state"]="completed";self.hold(self.ev[:1])
        self.assertEqual(self.run_gate()["status"],"REVIEW_ACCEPTED")

if __name__=="__main__":unittest.main()

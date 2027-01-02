import sys
import unittest
from types import SimpleNamespace
from alignment_evidence import *

def fixture():
    return grid_group([10,20,30],[(0,0),(1,1),(2,1),(3,3)],[.8,.9,.7],[
        {"word":"alpha","tokens":[10],"start":0.,"end":.02,"probability":.8},
        {"word":"beta","tokens":[20],"start":.02,"end":.02,"probability":.9},
        {"word":"gamma","tokens":[30],"start":.02,"end":.06,"probability":.7}],
        sample_rate=16000,ticks_per_second=50,offset_samples=320,input_samples=3200)

class Fake:
    feature_extractor=SimpleNamespace(sampling_rate=16000)
    frames_per_second=100
    tokens_per_second=50
    def alignment(self):
        results=[SimpleNamespace(alignments=[(0,0),(1,1)],text_token_probs=[.8])]
        text_tokens=[[10]]
        return [[{"word":"alpha","tokens":[10],"start":0.,"end":.02,"probability":.8}]]
    def caller(self):
        segments=[[{"seek":0}]]
        return self.alignment()

def observer(m):
    return Observer(m,Fake.alignment.__code__,Fake.caller.__code__,
                    input_samples=3200,input_sha256="a"*64,model_sha256="b"*64,runtime_sha256="c"*64)

class Test(unittest.TestCase):
    def test_grid(self):
        self.assertEqual(fixture()["rows"][1]["global_model_grid_samples"],[640,640])
    def test_raw_zero_vs_collapse(self):
        g=fixture()
        rows=[{"word":"alpha","start":.02,"end":.02},{"word":"beta","start":.04,"end":.04},
              {"word":"gamma","start":.04,"end":.08}]
        out=classify([g],rows,sample_rate=16000,input_samples=3200)
        self.assertEqual([r["classification"] for r in out["rows"]],
            ["RAW_POSITIVE_FINAL_ZERO","RAW_ZERO_FINAL_ZERO","RAW_POSITIVE_FINAL_POSITIVE"])
        self.assertFalse(out["qualification"])
    def test_final_positive_raw_zero(self):
        rows=[{"word":"alpha","start":.02,"end":.04},{"word":"beta","start":.04,"end":.05},
              {"word":"gamma","start":.05,"end":.08}]
        self.assertEqual(classify([fixture()],rows,sample_rate=16000,input_samples=3200)["rows"][1]["classification"],"RAW_ZERO_FINAL_POSITIVE")
    def test_mapping_hold(self):
        self.assertEqual(classify([fixture()],[{"word":"unmatched","start":0,"end":.1}],
                         sample_rate=16000,input_samples=3200)["status"],"HOLD_ATOM_MAPPING_UNPROVEN")
    def test_invalid_grid(self):
        for args in [([(0,0),(2,1)],.02), ([(0,0),(1,1)],.03), ([(0,0),(1,200)],4)]:
            with self.subTest(args=args),self.assertRaises(InvalidEvidence):
                grid_group([1],args[0],[.9],[{"word":"x","tokens":[1],"start":0,"end":args[1],"probability":.9}],
                    sample_rate=16000,ticks_per_second=50,offset_samples=0,input_samples=3200)
    def test_bad_numbers(self):
        for val in (float("nan"),float("inf"),True,"0"):
            with self.subTest(val=val),self.assertRaises(InvalidEvidence):
                classify([fixture()],[{"word":"alpha","start":val,"end":.1}],sample_rate=16000,input_samples=3200)
    def test_profile_capture(self):
        m=Fake()
        o=observer(m)
        with o:m.caller()
        self.assertIsNone(sys.getprofile())
        self.assertEqual(o.receipt()["status"],"CAPTURED_DIAGNOSTIC_ONLY")
        self.assertFalse(o.receipt()["independent_alignment"])
    def test_wrong_caller_hold(self):
        m=Fake();o=observer(m)
        with o:m.alignment()
        self.assertEqual(o.receipt()["status"],"HOLD_INCOMPLETE")
        self.assertEqual(o.receipt()["groups"],[])
    def test_exception_cleanup(self):
        m=Fake();o=observer(m)
        with self.assertRaises(RuntimeError):
            with o:
                m.caller()
                raise RuntimeError()
        self.assertIsNone(sys.getprofile())
        self.assertEqual(o.receipt()["status"],"HOLD_INCOMPLETE")
    def test_existing_profile_untouched(self):
        m=Fake();o=observer(m)
        callback=lambda *args:None
        sys.setprofile(callback)
        try:
            with self.assertRaises(InvalidEvidence):
                with o:pass
            self.assertIs(sys.getprofile(),callback)
        finally:sys.setprofile(None)
    def test_budget_and_reuse(self):
        m=Fake();o=observer(m)
        with o:
            for _ in range(9):m.caller()
        self.assertEqual(o.receipt()["status"],"HOLD_INCOMPLETE")
        with self.assertRaises(InvalidEvidence):
            with o:pass
    def test_invalid_provenance(self):
        m=Fake()
        with self.assertRaises(InvalidEvidence):
            Observer(m,Fake.alignment.__code__,Fake.caller.__code__,input_samples=1,input_sha256="no",model_sha256="b"*64,runtime_sha256="c"*64)

if __name__=="__main__":unittest.main()

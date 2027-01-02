"""Public-safe synthetic scene plan; no asset or runtime consumption."""
import copy,json,hashlib,unittest
from decimal import Decimal
from fractions import Fraction
from bridge import BridgeError,compile_bridge,frame_state,inert_html,verify_fixture,sample_keyframes,sec,validate_contract
H=hashlib.sha256(b"synthetic-only").hexdigest()
def shot(i,a,b,route="primary"):
    return {"id":f"s{i}","profile":"macro_3d","start_frame":a,"end_frame":b,"asset_ids":["mesh"],"visual_action":"Object changes position","visible_result":"Clear endpoint is visible","camera_track":"locked","renderer":route,"purpose":"native_review"}
def plan():
    return {"contract_version":"0.1","fps":30,"output":{"width":1080,"height":1920,"codec":"h264","pix_fmt":"yuv420p","crf":18},"total_frames":137,
            "shots":[shot(1,0,31),shot(2,31,92,"alternative"),shot(3,92,137)],"dependencies":[{"id":"mesh","sha256":H},{"id":"engine","sha256":H}],"runtime_ids":["engine"]}
def caps():
    return [{"start_frame":2,"end_frame":11,"lines":[["First","move"]],"active_word":0},
            {"start_frame":11,"end_frame":20,"lines":[["First","move"]],"active_word":1},
            {"start_frame":92,"end_frame":112,"lines":[["Clear"],["result."]],"active_word":1}]
def build(p=None,c=None):return compile_bridge(json.dumps(plan() if p is None else p),json.dumps(caps() if c is None else c))
class TestBridge(unittest.TestCase):
    def test_exact_root_and_all_frames(self):
        c=build();self.assertEqual(c["duration_seconds"],sec(137));self.assertEqual(c["fps"],30);self.assertFalse(c["publish"]);self.assertFalse(c["audio"]["music"])
        self.assertEqual(c["status"],"HOLD_RUNTIME_UNQUALIFIED");self.assertFalse(c["runtime_executed"])
        for f in range(137):
            q=frame_state(c,f);start=0 if f<31 else 31 if f<92 else 92
            self.assertEqual(q["local_frame"],f-start)
        self.assertIsNone(frame_state(c,0)["caption_id"]);self.assertEqual(frame_state(c,11)["active_word"],1);self.assertIsNone(frame_state(c,20)["caption_id"])
        self.assertEqual(c["shots"][1]["prior_route"],"alternative")
    def test_absolute_random_seek_and_endpoints(self):
        c=build();frames=[136,0,92,31,20,11,2,136,0]
        results=[frame_state(c,f) for f in frames];self.assertEqual(results[0],results[7]);self.assertEqual(results[1],results[8])
        for f in [-1,137,False,1.5]:
            with self.assertRaises(BridgeError):frame_state(c,f)
    def test_decimal_round_trip_all_supported_boundaries(self):
        for f in range(1801):
            self.assertLess(abs(Decimal(sec(f))*30-f),Decimal("0.00000001"))
        for a,b in [(0,1),(1,2),(31,92),(92,137),(1799,1800)]:
            self.assertLess(abs(Decimal(sec(a))+Decimal(sec(b-a))-Decimal(sec(b))),Decimal("0.000000001"))
    def test_static_fixture_exact_and_inert(self):
        c=build();s=inert_html(c);r=verify_fixture(c,s)
        self.assertEqual(r["clips"],6);self.assertIn('data-no-timeline=""',s);self.assertIn('data-fps="30"',s);self.assertIn('data-track-index="0"',s);self.assertIn('data-track-index="1"',s)
        self.assertIn('94px',s);self.assertIn('background:transparent',s);self.assertIn('<span class="active">result.</span>',s)
        for bad in ["<script","<audio","<video","<iframe","http://","https://","src=","href=","@import","url("]:self.assertNotIn(bad,s)
        with self.assertRaises(BridgeError):verify_fixture(c,s.replace("Timing placeholder","<script>bad</script>"))
    def test_forged_contract_rejected(self):
        for key,value in [("composition_id",'"><script>x</script>'),("publish",True),("runtime_executed",True)]:
            c=build();c[key]=value
            with self.assertRaises(BridgeError):inert_html(c)
        c=build();c["shots"][0]["dom_id"]='x" onclick="bad'
        with self.assertRaises(BridgeError):inert_html(c)
        c=build();c["captions"][0]["lines"]=[["<script>"]]
        with self.assertRaises(BridgeError):inert_html(c)
    def test_invalid_fps_dimensions_frames(self):
        for v in [29,29.97,30.0,True]:
            p=plan();p["fps"]=v
            with self.assertRaises(BridgeError):build(p)
        p=plan();p["output"]["width"]=540
        with self.assertRaises(BridgeError):build(p)
        p=plan();p["total_frames"]=138
        with self.assertRaises(BridgeError):build(p)
    def test_gaps_overlap_duplicate_id_and_missing_dep(self):
        for a in [30,32]:
            p=plan();p["shots"][1]["start_frame"]=a
            with self.assertRaises(BridgeError):build(p)
        p=plan();p["shots"][1]["id"]="s1"
        with self.assertRaises(BridgeError):build(p)
        p=plan();p["shots"][2]["asset_ids"]=["missing"]
        with self.assertRaises(BridgeError):build(p)
    def test_caption_bounds_overlap_active(self):
        for k,v in [("end_frame",138),("active_word",9),("lines",[["a"],["b"],["c"]]),("lines",[["<svg>"]])]:
            c=caps();c[0][k]=v
            with self.assertRaises(BridgeError):build(c=c)
        c=caps();c[1]["start_frame"]=10
        with self.assertRaises(BridgeError):build(c=c)
    def test_no_music_publishing_or_asset_path_input(self):
        for k,v in [("music",True),("publish",True),("audio",{"src":"/private.wav"})]:
            p=plan();p[k]=v
            with self.assertRaises(BridgeError):build(p)
        p=plan();p["shots"][0]["asset_ids"]=["https://bad.example/file"]
        with self.assertRaises(BridgeError):build(p)
    def test_duplicate_nonfinite_and_bad_json(self):
        for p in ['{"fps":30,"fps":30}','{"fps":NaN}',"\ud800","[",b"\xff"]:
            with self.assertRaises(BridgeError):compile_bridge(p)
    def test_keyframe_seek_exact_fraction(self):
        p=json.dumps([{"frame":0,"value":0},{"frame":15,"value":100},{"frame":30,"value":40}])
        self.assertEqual(sample_keyframes(p,30),40);self.assertEqual(sample_keyframes(p,0),0);self.assertEqual(sample_keyframes(p,7),Fraction(140,3));self.assertEqual(sample_keyframes(p,20),80)
        self.assertEqual(sample_keyframes(p,7),sample_keyframes(p,7))
        for q,f in [('[{"frame":1,"value":0},{"frame":1,"value":2}]',1),('[{"frame":0,"value":0},{"frame":2,"value":1.5}]',1),(p,31)]:
            with self.assertRaises(BridgeError):sample_keyframes(q,f)
    def test_object_hooks_cannot_execute_during_contract_validation(self):
        hits=[]
        class Trap:
            def __eq__(self,other):
                hits.append("eq");return True
            def __str__(self):
                hits.append("str");return "main"
        c=build();c["composition_id"]=Trap()
        with self.assertRaises(BridgeError):inert_html(c)
        self.assertEqual(hits,[])
        c=build();c["shots"].append(c)
        with self.assertRaises(BridgeError):validate_contract(c)
    def test_synthetic_fixture_repeat_hash(self):
        a=build();b=build();self.assertEqual(a,b);self.assertEqual(inert_html(a),inert_html(b));validate_contract(a)

if __name__=="__main__":unittest.main(verbosity=2)

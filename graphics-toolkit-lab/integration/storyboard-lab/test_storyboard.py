"""Synthetic metadata: no actual script, ad, content or rendered shots."""
import copy
import json
import unittest
from storyboard import parse_payload,preflight,StoryboardError,MAX_BYTES

def fixture(kind="cultural",cta=False,policy=False):
    # Abstract placeholders exclusively for gate tests, not proposed creative content.
    descriptors=[
        ("shot-a",0,45,"locked","wide",["hook","problem"],"initial","notice","problem-state",12),
        ("shot-b",45,120,"macro_push","macro",["action"],"problem-state","adjust","changed-state",None),
        ("shot-c",120,210,"orbit","close",["result"],"changed-state","reveal","observed-state",None),
    ]
    if cta:
        descriptors.append(("shot-d",210,270,"locked","medium",["cta"],"observed-state","offer","offer-visible",None))
    scene={"contract_version":"0.1","fps":30,"total_frames":descriptors[-1][2],"shots":[]}
    board={"version":"0.1","kind":kind,"beats":[],"cta_policy":None}
    for i,(ident,start,end,camera,scale,roles,before,action,result,hook) in enumerate(descriptors):
        scene["shots"].append({"id":ident,"start_frame":start,"end_frame":end,"camera_track":camera,"asset_ids":["fixture-prop"],
              "visual_action":f"Fixture action number {i}","visible_result":f"Fixture result number {i}"})
        board["beats"].append({"shot_id":ident,"roles":roles,"scale":scale,"thread":"fixture-thread","input_token":before,
               "action_token":action,"result_token":result,"hook_frame":hook,"cta_overlay":policy})
    if policy:
        board["cta_policy"]={"active_earliest_frame":210,"active_latest_frame":240,"require_persistent_overlay":True}
    return scene,board

class GateTests(unittest.TestCase):
    def test_valid_cultural_structure_no_production_claim(self):
        scene,board=fixture()
        payload=parse_payload(json.dumps({"scene_plan":scene,"storyboard":board}))
        actual=preflight(payload["scene_plan"],payload["storyboard"])
        self.assertEqual(actual["status"],"PASS_STRUCTURE_ONLY")
        self.assertEqual(actual["causal_chain"],["shot-a","shot-b","shot-c"])
        self.assertEqual(actual["hook_frame"],12)
        self.assertFalse(actual["render_ready"])
        self.assertFalse(actual["publication_ready"])
        self.assertGreater(len(actual["human_review_required"]),2)

    def test_timeline_hook_and_exact_id_rejection(self):
        for patch in ({"fps":29},{"total_frames":211}):
            scene,board=fixture();scene.update(patch)
            with self.assertRaises(StoryboardError):preflight(scene,board)
        scene,board=fixture();scene["shots"][1]["start_frame"]=44
        with self.assertRaisesRegex(StoryboardError,"clock"):preflight(scene,board)
        scene,board=fixture();board["beats"][0]["hook_frame"]=60
        with self.assertRaisesRegex(StoryboardError,"hook"):preflight(scene,board)
        scene,board=fixture();board["beats"][0]["roles"]=["problem"];board["beats"][0]["hook_frame"]=None
        with self.assertRaisesRegex(StoryboardError,"hook"):preflight(scene,board)
        scene,board=fixture();board["beats"][1]["shot_id"]="other"
        with self.assertRaisesRegex(StoryboardError,"match"):preflight(scene,board)

    def test_causal_states_and_same_thread_required(self):
        scene,board=fixture();board["beats"][1]["input_token"]="unrelated"
        with self.assertRaisesRegex(StoryboardError,"linked"):preflight(scene,board)
        scene,board=fixture();board["beats"][1]["thread"]="other"
        with self.assertRaisesRegex(StoryboardError,"linked"):preflight(scene,board)
        scene,board=fixture();board["beats"][0]["roles"].append("action")
        with self.assertRaisesRegex(StoryboardError,"separate"):preflight(scene,board)

    def test_duplicate_shots_or_identical_camera_modes_rejection(self):
        scene,board=fixture();scene["shots"][2]["id"]="shot-b"
        with self.assertRaisesRegex(StoryboardError,"duplicate"):preflight(scene,board)
        scene,board=fixture()
        for shot in scene["shots"]:shot["camera_track"]="locked"
        with self.assertRaisesRegex(StoryboardError,"camera modes"):preflight(scene,board)
        scene,board=fixture();scene["shots"][2]["camera_track"]=scene["shots"][1]["camera_track"]
        board["beats"][2]["scale"]=board["beats"][1]["scale"]
        # Renaming tokens or IDs cannot hide exact duplicate scene-label/asset/camera/scale shot.
        for key in ("visual_action","visible_result"):scene["shots"][2][key]=scene["shots"][1][key]
        with self.assertRaisesRegex(StoryboardError,"repeated identical"):preflight(scene,board)
        scene,board=fixture();scene["shots"][2]["camera_track"]=scene["shots"][1]["camera_track"]
        board["beats"][2]["scale"]=board["beats"][1]["scale"]
        for key in ("action_token","result_token"):board["beats"][2][key]=board["beats"][1][key]
        board["beats"][2]["input_token"]="other-before"
        with self.assertRaisesRegex(StoryboardError,"repeated identical"):preflight(scene,board)

    def test_establishment_and_detail_progression_required(self):
        scene,board=fixture()
        for beat in board["beats"]:beat["scale"]="wide"
        with self.assertRaisesRegex(StoryboardError,"progression"):preflight(scene,board)
        scene,board=fixture();board["beats"][0]["scale"]="macro"
        with self.assertRaisesRegex(StoryboardError,"progression"):preflight(scene,board)

    def test_app_timing_contract_persistent_overlay_and_late_active_cta(self):
        scene,board=fixture("app_ad",cta=True,policy=True)
        out=preflight(scene,board)
        self.assertTrue(out["cta_timing_policy_checked"])
        self.assertEqual(out["passive_overlay_shots"],4)
        self.assertEqual(out["payoff_complete_frame"],210)
        self.assertEqual(out["first_active_cta_frame"],210)
        broken=copy.deepcopy(board);broken["beats"][1]["cta_overlay"]=False
        with self.assertRaisesRegex(StoryboardError,"overlay missing"):preflight(scene,broken)
        broken=copy.deepcopy(board);broken["cta_policy"]["active_earliest_frame"]=220
        with self.assertRaisesRegex(StoryboardError,"outside declared timing"):preflight(scene,broken)
        broken=copy.deepcopy(board);broken["beats"][1]["roles"]=["cta"];broken["beats"][2]["roles"]=["action"];broken["beats"][2]["input_token"]="problem-state";broken["beats"][3]["roles"]=["result"];broken["beats"][3]["scale"]="close"
        with self.assertRaisesRegex(StoryboardError,"payoff result must precede"):preflight(scene,broken)

    def test_optional_app_cta_policy_requires_human_review(self):
        scene,board=fixture("app_ad",cta=True)
        out=preflight(scene,board);self.assertFalse(out["cta_timing_policy_checked"])
        self.assertTrue(any("undeclared" in s for s in out["human_review_required"]))
        scene,board=fixture();board["cta_policy"]={"active_earliest_frame":1,"active_latest_frame":2,"require_persistent_overlay":False}
        with self.assertRaisesRegex(StoryboardError,"only for app_ad"):preflight(scene,board)

    def test_malformed_roles_tokens_json_and_nonfinite(self):
        for raw in ['{"scene_plan":NaN,"storyboard":{}}','{"scene_plan":{},"scene_plan":{},"storyboard":{}}']:
            with self.assertRaises(StoryboardError):parse_payload(raw)
        scene,board=fixture();board["beats"][0]["roles"]=["hook","problem","unapproved"]
        with self.assertRaisesRegex(StoryboardError,"role"):preflight(scene,board)
        scene,board=fixture();board["beats"][1]["action_token"]="../arbitrary"
        with self.assertRaisesRegex(StoryboardError,"token"):preflight(scene,board)
        scene,board=fixture();scene["shots"][0]["visual_action"]="https://example.invalid/"
        with self.assertRaisesRegex(StoryboardError,"plain text"):preflight(scene,board)

    def test_raw_character_byte_and_label_bounds_before_normalization(self):
        with self.assertRaisesRegex(StoryboardError,"raw length"):
            parse_payload(" "*(MAX_BYTES+1))
        with self.assertRaisesRegex(StoryboardError,"byte limit"):
            parse_payload("é"*(MAX_BYTES//2+1))
        with self.assertRaisesRegex(StoryboardError,"Unicode"):
            parse_payload("\ud800")
        scene,board=fixture()
        scene["shots"][0]["visual_action"]=" "*300+"valid action"
        with self.assertRaisesRegex(StoryboardError,"label raw character"):
            preflight(scene,board)
        scene,board=fixture()
        scene["shots"][0]["visible_result"]="😀"*140
        with self.assertRaisesRegex(StoryboardError,"label raw UTF-8 byte"):
            preflight(scene,board)
        scene,board=fixture()
        scene["shots"][0]["visual_action"]=" "*5000+"valid action"
        with self.assertRaisesRegex(StoryboardError,"direct JSON raw string"):
            preflight(scene,board)

    def test_direct_payload_aggregate_limits_and_record_shapes(self):
        scene,board=fixture()
        # Each string and the container individually fit, but aggregate > 1MiB.
        scene["extra"]=["x"*4096]*256
        with self.assertRaisesRegex(StoryboardError,"byte limit"):
            preflight(scene,board)
        scene,board=fixture();scene["dependencies"]=[{}]*257
        with self.assertRaisesRegex(StoryboardError,"container limit"):
            preflight(scene,board)
        scene,board=fixture();scene["dependencies"]=[{"id":"fixture"}]
        with self.assertRaisesRegex(StoryboardError,"dependency record"):
            preflight(scene,board)
        scene,board=fixture();scene["shots"][0]["unexpected"]="value"
        with self.assertRaisesRegex(StoryboardError,"scene shot"):
            preflight(scene,board)
        scene,board=fixture();scene["loop"]=scene
        with self.assertRaisesRegex(StoryboardError,"cyclic"):
            preflight(scene,board)
        scene,board=fixture();scene["extra"]=float("nan")
        with self.assertRaisesRegex(StoryboardError,"nonfinite direct JSON"):
            preflight(scene,board)

if __name__=="__main__":
    unittest.main()

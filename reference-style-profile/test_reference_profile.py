import unittest,json,copy
from reference_profile import review,FLAGS
def raw(x):return json.dumps(x).encode()
def sample():
    s={'profile':'photo_director_reference','variation_authorized':False,'variation_note':'','canvas':[1080,1920],'asset_fit':'contain','title_px':78,'title_top':80,'label_px':49,'badge_px':40,'note_px':34,'word_caption_px':94,'label_dynamic_below_title':True,'layer_state_reset':True}
    def shot(id,a,b,role,ctx,kind):
        return {'id':id,'start_frame':a,'end_frame':b,'role':role,'context':ctx,'asset_ids':['asset'],'action':kind,'action_start':a,'action_end':b,'subject_roi':[180,600,900,1100],'protected_roi':[180,600,900,1100],'visible_result':'Visible local change','title_rect':[50,80,1030,260],'label_rect':[90,300,990,370],'caption_rect':[80,1280,1000,1560],'evidence':{'state':'decoded_reviewed','artifact_sha256':'a'*64,'first_frame':a,'last_frame':b-1,'relative_actor_motion_observed':kind!='static_context','first_visible_change_frame':a+1 if kind!='static_context' else None,'protected_region_preserved':True,'observation':'Declared synthetic review example'}}
    return {'schema':'reference-style-review-v1','frames':90,'fps':30,'style':s,'assets':[{'id':'asset','sha256':'b'*64,'origin':'original_photo','rights_declared':True,'subject':'Synthetic object'}],'shots':[shot('hook',0,60,'hook','detail','local_translation'),shot('payoff',60,90,'payoff','room','static_context')],'transition_observations':[{'from_shot':'hook','to_shot':'payoff','kind':'cut','duration_frames':0,'decoded_reviewed':True,'no_unintended_layer':True,'observation':'Declared adjacent cuts'}],'feedback':{'state':'owner_feedback_applied','summary':'Demonstration feedback','response':'Changed local motion'},'review':{'reviewer_kind':'independent_human','reviewed_candidate_sha256':'a'*64,'observations':{k:'yes'for k in FLAGS},'qualitative_decision':'accept_for_review','owner_signoff':'accepted'}}
class Tests(unittest.TestCase):
    def verdict(self,x):return review(raw(x))
    def test_shape_only_complete(self):
        r=self.verdict(sample());self.assertEqual(r['status'],'DECLARED_REFERENCE_REVIEW_COMPLETE_ONLY');self.assertFalse(r['production_ready']);self.assertFalse(r['actual_media_opened']);self.assertFalse(r['reviewer_identity_verified'])
    def test_camera_hook(self):
        x=sample();x['shots'][0]['action']='camera_only';r=self.verdict(x);self.assertIn('FIRST_TWO_SECONDS_NO_VERIFIED_LOCAL_HOOK_ACTION',r['issues'])
    def test_planned_not_decoded(self):
        x=sample();x['shots'][0]['evidence'].update(state='planned',artifact_sha256=None);self.assertEqual(self.verdict(x)['status'],'HOLD')
    def test_timeline_gap(self):
        x=sample();x['shots'][1]['start_frame']=61
        with self.assertRaises(ValueError):self.verdict(x)
    def test_label_collision(self):
        x=sample();x['shots'][0]['label_rect']=[90,200,990,300];self.assertIn('TITLE_LABEL_COLLISION',self.verdict(x)['issues'])
    def test_caption_collision(self):
        x=sample();x['shots'][0]['caption_rect']=[200,900,900,1400];self.assertIn('SUBJECT_CAPTION_COLLISION',self.verdict(x)['issues'])
    def test_layer_reset(self):
        x=sample();x['style']['layer_state_reset']=False;self.assertIn('NO_ABSOLUTE_FRAME_LAYER_RESET',self.verdict(x)['issues'])
    def test_unknown_rights(self):
        x=sample();x['assets'][0]['rights_declared']=False;self.assertIn('ASSET_RIGHTS_UNKNOWN',self.verdict(x)['issues'])
    def test_unapproved_variation(self):
        x=sample();x['style']['title_px']=90;self.assertEqual(self.verdict(x)['status'],'HOLD')
    def test_alternative(self):
        x=sample();x['style'].update(profile='approved_alternative',variation_authorized=True,variation_note='Declared approved alternative',title_px=90);x['feedback']['state']='owner_approved_alternative';self.assertEqual(self.verdict(x)['status'],'DECLARED_REFERENCE_REVIEW_COMPLETE_ONLY')
    def test_transition_missing(self):
        x=sample();x['transition_observations']=[];self.assertIn('TRANSITION_EVIDENCE_MISSING',self.verdict(x)['issues'])
    def test_transition_layer_error(self):
        x=sample();x['transition_observations'][0]['no_unintended_layer']=False;self.assertEqual(self.verdict(x)['status'],'HOLD')
    def test_unknown_review(self):
        x=sample();x['review']['observations']['visible_payoff']='unknown';self.assertEqual(self.verdict(x)['status'],'HOLD')
    def test_agent_only(self):
        x=sample();x['review']['reviewer_kind']='agent_only';self.assertIn('INDEPENDENT_QUALITATIVE_REVIEW_PENDING',self.verdict(x)['issues'])
    def test_owner_reject(self):
        x=sample();x['review']['owner_signoff']='rejected';self.assertEqual(self.verdict(x)['status'],'HOLD')
    def test_protected_region(self):
        x=sample();x['shots'][0]['evidence']['protected_region_preserved']=False;self.assertIn('LOCAL_ACTION_NOT_DEMONSTRATED',self.verdict(x)['issues'])
    def test_longer_hook_early_visible(self):
        x=sample();x['shots'][0]['end_frame']=70;x['shots'][0]['action_end']=70;x['shots'][0]['evidence']['last_frame']=69;x['shots'][1]['start_frame']=70;x['shots'][1]['action_start']=70;x['shots'][1]['evidence']['first_frame']=70
        self.assertEqual(self.verdict(x)['status'],'DECLARED_REFERENCE_REVIEW_COMPLETE_ONLY')
    def test_late_hook_change(self):
        x=sample();x['shots'][0]['end_frame']=70;x['shots'][0]['action_end']=70;x['shots'][0]['evidence'].update(last_frame=69,first_visible_change_frame=60);x['shots'][1]['start_frame']=70;x['shots'][1]['action_start']=70;x['shots'][1]['evidence']['first_frame']=70
        self.assertIn('FIRST_TWO_SECONDS_NO_VERIFIED_LOCAL_HOOK_ACTION',self.verdict(x)['issues'])
    def test_wrong_reviewed_candidate(self):
        x=sample();x['review']['reviewed_candidate_sha256']='c'*64;self.assertIn('REVIEW_CANDIDATE_IDENTITY_MISMATCH',self.verdict(x)['issues'])
    def test_duplicate_json(self):
        with self.assertRaises(ValueError):review(b'{"a":1,"a":2}')
if __name__=='__main__':unittest.main()

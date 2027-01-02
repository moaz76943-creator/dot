import unittest
import json
from pathlib import Path
from gate import evaluate
S='a'*64
D='b'*64

def event(role,a,b,kind='physical_motion',hook=False):
    return dict(role=role,start=a,end=b,kind=kind,decoded_review=True,specific_visual_change=True,evidence_sha256=D,hook_payoff=hook)

def good():
    return dict(sha256=S,frames=300,fps=30,complete_review=True,topic_useful=True,
                hook_understandable_without_audio=True,events=[event('contrast',0,50,hook=True),event('mechanism',85,155),event('result',220,250)])

class Gate(unittest.TestCase):
    def test_complete_is_not_release(self): self.assertEqual(evaluate(good(),S,300)['status'],'EDITORIAL_EVIDENCE_COMPLETE_ONLY')
    def test_camera_only(self):
        d=good();d['events'][0]['kind']='camera_pan';self.assertIn('no_verified_visual_payoff_by_two_seconds',evaluate(d,S,300)['issues'])
    def test_caption_and_cut(self):
        d=good();d['events'][1]['kind']='caption';d['events'][2]['kind']='cut';self.assertIn('causal_action_gap_over_three_seconds',evaluate(d,S,300)['issues'])
    def test_stale(self): self.assertEqual(evaluate(good(),'c'*64,300)['issues'],['stale_or_wrong_artifact'])
    def test_owner_rejection(self):
        d=good();d['owner_rejected']=True;self.assertIn('owner_rejected',evaluate(d,S,300)['issues'])
    def test_late_first_event(self):
        d=good();d['events'][0]['start']=16;self.assertIn('no_verified_visual_payoff_by_two_seconds',evaluate(d,S,300)['issues'])
    def test_long_gap(self):
        d=good();d['events'][1]['end']=120;self.assertEqual(evaluate(d,S,300)['longest_unexplained_gap_frames'],100)
        self.assertEqual(evaluate(d,S,300)['status'],'HOLD')
    def test_preview_not_complete(self):
        d=good();d['complete_review']=False;self.assertIn('complete_render_not_reviewed',evaluate(d,S,300)['issues'])
    def test_duplicate_role(self):
        d=good();d['events'][2]['role']='mechanism';self.assertIn('invalid_or_noncausal_event',evaluate(d,S,300)['issues'])
    def test_no_verified_visual(self):
        d=good();d['events'][0]['decoded_review']=False;self.assertIn('no_verified_visual_payoff_by_two_seconds',evaluate(d,S,300)['issues'])
    def test_weak_hook(self):
        d=good();d['hook_understandable_without_audio']=False;self.assertIn('topic_or_visual_hook_unverified',evaluate(d,S,300)['issues'])
    def test_invalid_frame(self):
        d=good();d['events'][0]['end']=301;self.assertEqual(evaluate(d,S,300)['status'],'HOLD')
    def test_malformed_kind(self):
        d=good();d['events'][0]['kind']=[];self.assertEqual(evaluate(d,S,300)['status'],'HOLD')
    def test_real_negative_reviews_still_hold(self):
        v=json.loads(Path('historical-negative.json').read_text())['cases']
        self.assertEqual(set(v),{'rejected_window_review','particle_motion_preview'})
        for case in v.values():
            r=case['review'];actual=evaluate(r,r['sha256'],r['frames']);self.assertEqual(actual,case['result']);self.assertEqual(actual['status'],'HOLD')
if __name__=='__main__': unittest.main()

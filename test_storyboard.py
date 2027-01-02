import unittest,json,copy,hashlib
from pathlib import Path
from storyboard import review_index,html_index,render_phone_html
BASE=json.loads((Path(__file__).parent/'example-editorial.json').read_text())
def fixture():
    ed=copy.deepcopy(BASE)
    s=[]
    for c in ed['audio_clock']['episode']['chapters']:
        for shot in c['shots']:
            a,b=shot['timeline_in'],shot['timeline_out']
            s.append({'id':shot['id'],'role':'hook' if a==0 else 'context','context':'Synthetic geometric marker','action_kind':'local_translation','action_start':a,'action_end':b,'visible_result':'Planned moving marker, not a verified observation','observation':{'state':'planned','artifact_sha256':None,'first_frame':None,'last_frame':None,'first_visible_change_frame':None,'relative_actor_motion_observed':False,'subject_preserved':False,'note':'Await actual decoded inspection'}})
    return {'schema':'long-storyboard-v1','editorial':ed,'shot_reviews':s,'chapter_proxies':[]}
def raw(x):return json.dumps(x).encode()
def proxy(x,buf=b'fictional bytes'):
    x['chapter_proxies']=[{'id':'chapter-one','relative_path':'artifacts/chapter-one.mp4','sha256':hashlib.sha256(buf).hexdigest(),'bytes':len(buf),'frames':900,'fps':{'num':15,'den':1},'admission_receipt_sha256':'b'*64}]
class Tests(unittest.TestCase):
    def test_exact_clock(self):
        r=review_index(raw(fixture()));self.assertEqual(r['frames'],1350);self.assertEqual(r['chapters'][1]['start_sample'],2880000);self.assertEqual(r['shots'][1]['start_seconds'],{'num':30,'den':1});self.assertFalse(r['production_ready'])
    def test_planned_hold(self):
        r=review_index(raw(fixture()));self.assertIn('intro:DECODED_REVIEW_PENDING',r['issues']);self.assertFalse(r['actual_phone_playback_verified'])
    def test_unknown_asset(self):
        x=fixture();x['editorial']['audio_clock']['episode']['chapters'][0]['shots'][0]['asset']='unknown'
        with self.assertRaises(ValueError):review_index(raw(x))
    def test_duplicate_shot(self):
        x=fixture();x['shot_reviews'].append(x['shot_reviews'][0])
        with self.assertRaises(ValueError):review_index(raw(x))
    def test_out_of_bounds(self):
        x=fixture();x['shot_reviews'][0]['action_end']=451
        with self.assertRaises(ValueError):review_index(raw(x))
    def test_missing_review(self):
        x=fixture();x['shot_reviews'].pop()
        with self.assertRaises(ValueError):review_index(raw(x))
    def test_wrong_rights(self):
        x=fixture();x['editorial']['asset_rights'][0]['commercial_use_declared']=False
        with self.assertRaises(ValueError):review_index(raw(x))
    def test_fake_planned_evidence(self):
        x=fixture();x['shot_reviews'][0]['observation']['relative_actor_motion_observed']=True
        with self.assertRaises(ValueError):review_index(raw(x))
    def test_camera_only_separate(self):
        x=fixture();r=x['shot_reviews'][0];r['action_kind']='camera_only';r['observation'].update(state='decoded_reviewed',artifact_sha256='a'*64,first_frame=0,last_frame=449,first_visible_change_frame=1,relative_actor_motion_observed=True,subject_preserved=True)
        out=review_index(raw(x));self.assertFalse(out['shots'][0]['local_action_observed_declared']);self.assertIn('intro:CAMERA_OR_CONTEXT_MISLABELED',out['issues'])
    def test_proxy_no_admission_no_link(self):
        x=fixture();proxy(x);r=review_index(raw(x));self.assertIsNone(r['chapters'][0]['proxy_link']);self.assertNotIn('href=',html_index(r))
    def test_proxy_admitted_bytes(self):
        x=fixture();proxy(x);r=review_index(raw(x),{'chapter-one':b'fictional bytes'});self.assertIn('href="artifacts/chapter-one.mp4"',html_index(r));self.assertFalse(r['actual_proxy_decode_verified'])
    def test_proxy_wrong_hash(self):
        x=fixture();proxy(x)
        with self.assertRaises(ValueError):review_index(raw(x),{'chapter-one':b'wrong'})
    def test_proxy_traversal(self):
        x=fixture();proxy(x);x['chapter_proxies'][0]['relative_path']='../secret.mp4'
        with self.assertRaises(ValueError):review_index(raw(x))
    def test_proxy_external(self):
        x=fixture();proxy(x);x['chapter_proxies'][0]['relative_path']='https://example.org/video.mp4'
        with self.assertRaises(ValueError):review_index(raw(x))
    def test_proxy_clock(self):
        x=fixture();proxy(x);x['chapter_proxies'][0]['frames']=901
        with self.assertRaises(ValueError):review_index(raw(x))
    def test_unknown_admission(self):
        with self.assertRaises(ValueError):review_index(raw(fixture()),{'unknown':b'x'})
    def test_html_no_web(self):
        s=html_index(review_index(raw(fixture())));self.assertNotIn('<script',s);self.assertNotIn('http://',s);self.assertNotIn('https://',s);self.assertIn('viewport',s)
    def test_malformed_source_claim(self):
        x=fixture();x['editorial']['shot_notes'][0]['claim_ids']=['unknown']
        with self.assertRaises(ValueError):review_index(raw(x))
    def test_preferred_html_entrypoint(self):
        s=render_phone_html(raw(fixture()));self.assertNotIn('href=',s);self.assertIn('Review declarations only',s)
    def test_duplicate_json(self):
        with self.assertRaises(ValueError):review_index(b'{"a":1,"a":2}')
if __name__=='__main__':unittest.main()

import unittest,copy,json,tempfile,pathlib
from editorial import editorial_plan,resume_sidecars

base=json.loads((pathlib.Path(__file__).parent/'example-audio-clock.json').read_text())
def fixture():
    return {'schema':'long-editorial-v1','audio_clock':copy.deepcopy(base),'sources':[],'claims':[],'asset_rights':[{'id':'synthetic','asset_sha256':'a'*64,'rights_evidence_sha256':'c'*64,'license':'CC0-1.0','origin':'original_synthetic','attribution':'Original synthetic fixture','commercial_use_declared':True}],'shot_notes':[{'id':k,'claim_ids':[],'visual_intent':'Synthetic geometry marker','visual_role':'synthetic'}for k in ('intro','context','closing')],'cues':[{'id':'one','shot_id':'intro','start_sample':0,'end_sample':48000,'text':'Synthetic chapter marker','kind':'synthetic_label'},{'id':'two','shot_id':'closing','start_sample':2880000,'end_sample':2928000,'text':'Synthetic next chapter','kind':'synthetic_label'}],'layout':{'title':'Synthetic timing demonstration','thumbnail_title':'Clock test','canvas':[320,180],'safe_rect':[10,10,310,170],'title_rect':[20,15,150,50],'subject_rect':[160,60,300,160],'thumbnail_asset_id':'synthetic'}}
def raw(x):return json.dumps(x,ensure_ascii=False).encode()
class TestEditorial(unittest.TestCase):
    def test_valid(self):
        p,s=editorial_plan(raw(fixture()));self.assertEqual(p['total_samples'],4320000);self.assertIn(b'00:01:00,000 --> 00:01:01,000',s);self.assertFalse(p['production_ready'])
    def test_cue_overlap(self):
        x=fixture();x['cues'].insert(1,{**x['cues'][0],'id':'dup'})
        with self.assertRaises(ValueError):editorial_plan(raw(x))
    def test_wrong_shot(self):
        x=fixture();x['cues'][0]['shot_id']='closing'
        with self.assertRaises(ValueError):editorial_plan(raw(x))
    def test_fractional_clock(self):
        x=fixture();r={'num':30000,'den':1001};x['audio_clock']['episode']['fps']=r;x['audio_clock']['episode']['assets'][0]['fps']=r;x['cues']=[];p,_=editorial_plan(raw(x));self.assertEqual(p['total_samples'],2162160)
    def test_exact_claim_link(self):
        x=fixture();x['sources']=[{'id':'ref','url':'https://example.org/document','publisher':'Synthetic declared source','document_sha256':'d'*64,'retrieved_date':'2027-01-02','evidence_excerpt':'Synthetic example evidence'}];x['claims']=[{'id':'claim','statement':'Declared example statement','source_ids':['ref'],'editorial_scope':'qualified'}];x['shot_notes'][1].update(claim_ids=['claim'],visual_role='illustrative');p,_=editorial_plan(raw(x));self.assertFalse(p['claim_sources_independently_verified'])
    def test_missing_source(self):
        x=fixture();x['claims']=[{'id':'claim','statement':'Example','source_ids':['unknown'],'editorial_scope':'factual'}]
        with self.assertRaises(ValueError):editorial_plan(raw(x))
    def test_rights(self):
        x=fixture();x['asset_rights'][0]['commercial_use_declared']=False
        with self.assertRaises(ValueError):editorial_plan(raw(x))
    def test_rights_hash(self):
        x=fixture();x['asset_rights'][0]['asset_sha256']='d'*64
        with self.assertRaises(ValueError):editorial_plan(raw(x))
    def test_layout_collision(self):
        x=fixture();x['layout']['title_rect']=[160,60,300,160]
        with self.assertRaises(ValueError):editorial_plan(raw(x))
    def test_layout_asset(self):
        x=fixture();x['layout']['thumbnail_asset_id']='other'
        with self.assertRaises(ValueError):editorial_plan(raw(x))
    def test_caption_markup(self):
        x=fixture();x['cues'][0]['text']='<b>forbidden</b>'
        with self.assertRaises(ValueError):editorial_plan(raw(x))
    def test_invalid_url(self):
        x=fixture();x['sources']=[{'id':'ref','url':'file:///local','publisher':'Example','document_sha256':'d'*64,'retrieved_date':'2027-01-02','evidence_excerpt':'Example'}]
        with self.assertRaises(ValueError):editorial_plan(raw(x))
    def test_caption_sub_ms(self):
        x=fixture();x['cues'][0]['end_sample']=1
        with self.assertRaises(ValueError):editorial_plan(raw(x))
    def test_gap_is_not_claimed_narration_alignment(self):
        p,_=editorial_plan(raw(fixture()));self.assertFalse(p['actual_narration_verified']);self.assertFalse(p['actual_caption_pixels_verified'])
    def test_duplicate_input(self):
        with self.assertRaises(ValueError):editorial_plan(b'{"schema":"a","schema":"b"}')
    def test_exact_resume(self):
        t=tempfile.TemporaryDirectory()
        try:
            a=raw(fixture());r=resume_sidecars(t,a);self.assertEqual(r['state'],'CREATED');self.assertEqual(resume_sidecars(t,a)['state'],'REUSED_EXACT');b=a+b' ';self.assertNotEqual(resume_sidecars(t,b)['manifest_sha256'],r['manifest_sha256'])
        finally:t.cleanup()
    def test_mutation_hold(self):
        t=tempfile.TemporaryDirectory()
        try:
            a=raw(fixture());r=resume_sidecars(t,a);(pathlib.Path(t.name)/r['manifest_sha256']/'captions.srt').write_text('tampered')
            with self.assertRaises(ValueError):resume_sidecars(t,a)
        finally:t.cleanup()
    def test_interrupted_hold(self):
        import hashlib
        t=tempfile.TemporaryDirectory()
        try:
            a=raw(fixture());(pathlib.Path(t.name)/('pending-'+hashlib.sha256(a).hexdigest())).mkdir()
            self.assertEqual(resume_sidecars(t,a)['state'],'INTERRUPTED_OR_CONCURRENT_HOLD')
        finally:t.cleanup()
    def test_symlink_hold(self):
        t=tempfile.TemporaryDirectory()
        try:
            a=raw(fixture());r=resume_sidecars(t,a);p=pathlib.Path(t.name)/r['manifest_sha256']/'captions.srt';p.unlink();p.symlink_to('/dev/null')
            with self.assertRaises(OSError):resume_sidecars(t,a)
        finally:t.cleanup()
if __name__=='__main__':unittest.main()

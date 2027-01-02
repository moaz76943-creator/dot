import copy,json,pathlib,subprocess,sys,unittest
from accessibility_audit import audit,_contrast,_color


def node(**kw):
    n={'id':'button1','role':'button','name':'Continue','enabled':True,'hidden':False,'clickable':True,'keyboard_focusable':True,'focus_order':1,'target_rect':[10,10,48,48],'text_visible':True,'text_overflow':'no_reported','fg':'#FFFFFF','bg':'#000000'};n.update(kw);return n

def fixture():return {'schema':'accessibility-snapshot-v1','platform':'android','logical_unit':'dp','policy':{'min_target_width':48,'min_target_height':48,'min_text_contrast':4.5,'required_text_scales':[1,2],'require_keyboard_focus':True,'overlap_min_area':1},'direction':'ltr','rtl_review':'not_applicable','snapshots':[{'text_scale':1,'nodes':[node()]},{'text_scale':2,'nodes':[node()]}]}

def issues(report):return [x['reason'] for s in report['snapshots'] for x in s['issues']]

class Tests(unittest.TestCase):
    def test_consistent_unverified(self):
        r=audit(fixture());self.assertEqual(r['status'],'DECLARED_SNAPSHOT_CONSISTENT_UNVERIFIED');self.assertFalse(r['production_ready']);self.assertFalse(r['screen_reader_verified'])
    def test_target_width(self):
        f=fixture();f['snapshots'][0]['nodes'][0]['target_rect']=[0,0,40,48];self.assertIn('declared target below project policy',issues(audit(f)))
    def test_explicit_policy(self):
        f=fixture();f['policy']['min_target_width']=49;self.assertEqual(audit(f)['status'],'HOLD')
    def test_missing_name(self):
        f=fixture();f['snapshots'][0]['nodes'][0]['name']='  ';self.assertIn('missing accessible name',issues(audit(f)))
    def test_role(self):
        f=fixture();f['snapshots'][0]['nodes'][0]['role']='other';self.assertIn('clickable node has unresolved semantics',issues(audit(f)))
    def test_duplicate(self):
        f=fixture();f['snapshots'][0]['nodes'].append(node());self.assertIn('duplicate stable ID',issues(audit(f)))
    def test_missing_focus(self):
        f=fixture();f['snapshots'][0]['nodes'][0]['focus_order']=None;self.assertIn('focus order missing',issues(audit(f)))
    def test_focus_gap(self):
        f=fixture();f['snapshots'][0]['nodes'][0]['focus_order']=2;self.assertIn('focus rank sequence has gaps',issues(audit(f)))
    def test_hidden_focus(self):
        f=fixture();f['snapshots'][0]['nodes'][0]['hidden']=True;self.assertIn('hidden node has declared keyboard focus',issues(audit(f)))
    def test_disabled(self):
        f=fixture();f['snapshots'][0]['nodes'][0]['enabled']=False;self.assertIn('disabled keyboard focus requires platform review',issues(audit(f)))
    def test_overlap(self):
        f=fixture();f['snapshots'][0]['nodes'].append(node(id='button2',focus_order=2,target_rect=[20,20,48,48]));self.assertTrue(any('overlap' in x for x in issues(audit(f))))
    def test_edge_touch_not_overlap(self):
        f=fixture();
        for s in f['snapshots']:s['nodes'].append(node(id='button2',focus_order=2,target_rect=[58,10,48,48]))
        self.assertEqual(audit(f)['status'],'DECLARED_SNAPSHOT_CONSISTENT_UNVERIFIED')
    def test_missing_scale(self):
        f=fixture();f['snapshots'].pop();self.assertEqual(audit(f)['general_issues'][0]['scales'],[2.0])
    def test_overflow(self):
        f=fixture();f['snapshots'][1]['nodes'][0]['text_overflow']='yes_reported';self.assertIn('reported text overflow',issues(audit(f)))
    def test_contrast_math(self):self.assertAlmostEqual(_contrast(_color('#fffFFF'),_color('#000000')),21)
    def test_low_contrast(self):
        f=fixture();f['snapshots'][0]['nodes'][0]['fg']='#666666';self.assertIn('declared text contrast below project policy',issues(audit(f)))
    def test_unknown_contrast(self):
        f=fixture();f['snapshots'][0]['nodes'][0]['bg']=None;self.assertIn('exact opaque foreground/background contrast unavailable',issues(audit(f)))
    def test_rtl(self):
        f=fixture();f['direction']='rtl';f['rtl_review']='unknown';self.assertEqual(audit(f)['status'],'HOLD')
    def test_rtl_report_not_verified(self):
        f=fixture();f['direction']='rtl';f['rtl_review']='review_reported';self.assertFalse(audit(f)['rtl_layout_verified'])
    def test_wrong_units(self):
        f=fixture();f['logical_unit']='css_px'
        with self.assertRaises(ValueError):audit(f)
    def test_nonfinite(self):
        f=fixture();f['policy']['min_target_width']=float('nan')
        with self.assertRaises(ValueError):audit(f)
    def test_immutability(self):
        f=fixture();old=copy.deepcopy(f);audit(f);self.assertEqual(f,old)
    def test_cli(self):
        r=subprocess.run([sys.executable,'-B',str(pathlib.Path(__file__).with_name('accessibility_audit.py'))],input=json.dumps(fixture()).encode(),stdout=subprocess.PIPE,check=True);self.assertFalse(json.loads(r.stdout)['executed'])
    def test_duplicate_json(self):
        r=subprocess.run([sys.executable,'-B',str(pathlib.Path(__file__).with_name('accessibility_audit.py'))],input=b'{"platform":"web","platform":"ios"}',stdout=subprocess.PIPE);self.assertEqual(r.returncode,2)

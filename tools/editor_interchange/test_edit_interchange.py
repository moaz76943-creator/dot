import csv,io,json,unittest
from edit_interchange import canonical,compile_edit,verify_edit,frame_source,export_csv
def source(id='A',sha='a'*64,n=100):
 return {'id':id,'sha256':sha,'frame_count':n,'fps':30,'silent_visual':True,'verification_receipt_sha256':'c'*64}
def shot(id='S1',a=0,b=20,engine='three',src='A',sha='a'*64,p=5):
 return {'id':id,'timeline_start':a,'timeline_end_exclusive':b,'engine_hint':engine,'source':None if src is None else {'id':src,'sha256':sha,'in_frame':p,'out_frame_exclusive':p+b-a}}
def plan(shots=None):
 return {'schema':'dot-edit-plan-v1','fps':30,'total_frames':40,'origin_clock_sha256':'f'*64,'shots':shots or [shot(),shot('S2',20,40,'editor-b',p=50)]}
def reg(rows=None):return {'sources':[source()] if rows is None else rows}
def run(p=None,r=None):return json.loads(compile_edit(canonical(p or plan()),canonical(reg() if r is None else r)))
class Tests(unittest.TestCase):
 def test_exact_trim_and_head_tail_handles(self):
    q=run();self.assertEqual(q['status'],'BOUND_METADATA_ONLY');self.assertEqual(q['edits'][0]['source']['head_handle_frames'],5);self.assertEqual(q['edits'][0]['source']['tail_handle_frames'],75);self.assertFalse(q['assembly_authorized'])
 def test_half_open_mapping_at_cut(self):
    p,r=canonical(plan()),canonical(reg());self.assertEqual(frame_source(p,r,19)['source_frame'],24);self.assertEqual(frame_source(p,r,20)['source_frame'],50);self.assertEqual(frame_source(p,r,39)['source_frame'],69);self.assertRaises(ValueError,frame_source,p,r,40)
 def test_pending_layout_and_same_clock_on_bind(self):
    p=plan([shot(src=None),shot('S2',20,40,'alternate',src=None)]);q=run(p,reg([]));b=run();self.assertEqual(q['status'],'UNBOUND_LAYOUT_ONLY');self.assertEqual(q['pending_shots'],['S1','S2']);self.assertEqual(q['clock_sha256'],b['clock_sha256']);self.assertNotEqual(q['interchange_sha256'],b['interchange_sha256']);self.assertIsNone(frame_source(canonical(p),canonical(reg([])),0)['source_frame'])
 def test_mixed_pending_and_bound(self):
    p=plan([shot(),shot('S2',20,40,'any-editor',src=None)]);q=run(p);self.assertEqual(q['pending_shots'],['S2']);self.assertEqual(q['edits'][0]['source']['id'],'A')
 def test_engine_and_source_rebinding_clock_unchanged(self):
    p=plan();p['shots'][1]['engine_hint']='different-engine';p['shots'][1]['source']={'id':'B','sha256':'b'*64,'in_frame':2,'out_frame_exclusive':22};x=run(p,reg([source('B','b'*64,40),source()]));y=run();self.assertEqual(x['clock_sha256'],y['clock_sha256']);self.assertNotEqual(x['interchange_sha256'],y['interchange_sha256'])
 def test_gap_overlap_timeline_tail_and_duplicate(self):
    for shots in [[shot(),shot('S2',21,40)],[shot(),shot('S2',19,40)],[shot(),shot('S2',20,39)],[shot(),shot('S1',20,40)]]:
     self.assertRaises(ValueError,run,plan(shots))
 def test_source_hash_range_rate_unsafe_engine_and_no_retime(self):
    for shots in [[shot(sha='b'*64),shot('S2',20,40,p=50)],[shot(p=90),shot('S2',20,40)],[shot(engine='../cmd'),shot('S2',20,40)]]:
     self.assertRaises(ValueError,run,plan(shots))
    p=plan();p['shots'][0]['source']['out_frame_exclusive']=30;self.assertRaises(ValueError,run,p)
    r=reg();r['sources'][0]['fps']=29;self.assertRaises(ValueError,run,None,r)
 def test_unused_or_duplicate_source_and_audio(self):
    self.assertRaises(ValueError,run,None,reg([source(),source()]));self.assertRaises(ValueError,run,None,reg([source(),source('B','b'*64)]))
    r=reg();r['sources'][0]['silent_visual']=False;self.assertRaises(ValueError,run,None,r)
 def test_canonical_verify_reject_tamper_and_determinism(self):
    p,r=canonical(plan()),canonical(reg());q=compile_edit(p,r);self.assertTrue(verify_edit(q,p,r));self.assertEqual(q,compile_edit(p,r));self.assertRaises(ValueError,verify_edit,q+b' ',p,r)
 def test_exact_csv_mapping_and_no_formula(self):
    p,r=canonical(plan()),canonical(reg());rows=list(csv.DictReader(io.StringIO(export_csv(p,r))));self.assertEqual(rows[0]['source_in'],'5');self.assertEqual(rows[1]['timeline_start'],'20');self.assertEqual(rows[0]['clock_sha256'],run()['clock_sha256'])
    v=plan();v['shots'][0]['engine_hint']='=evil';self.assertRaises(ValueError,export_csv,canonical(v),r)
 def test_bytes_bounds_duplicate_fields_boolean_frames(self):
    self.assertRaises(ValueError,compile_edit,b'{"fps":30,"fps":30}',canonical(reg()));self.assertRaises(ValueError,compile_edit,plan(),canonical(reg()));p=plan();p['shots'][0]['timeline_start']=False;self.assertRaises(ValueError,run,p)
if __name__=='__main__':unittest.main()

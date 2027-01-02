import unittest
from shot_beat import inspect,TimelineError
def ev(f,b='closed',a='opened',p='opening',kind='state_change',subject='object',action='rotate'):
    return dict(frame=f,kind=kind,subject_id=subject,action_id=action,visible_payoff_id=p,before_token=b,after_token=a)
def shot(id,a,b,events,source='plate',view='locked'):
    return dict(id=id,start_frame=a,end_frame_exclusive=b,source_id=source,view_kind=view,events=events)
def plan(shots,total=None,fps=30):
    return dict(fps=fps,total_frames=total if total is not None else shots[-1]['end_frame_exclusive'],shots=shots)
class Tests(unittest.TestCase):
    def test_exact_boundary_inclusive(self):
        p=plan([shot('A',0,120,[ev(0)])]);r=inspect(p);self.assertEqual(r['long_intervals'],[]);self.assertEqual(r['longest_declared_interval_frames'],120);self.assertFalse(r['semantic_approval'])
    def test_one_frame_over(self):
        r=inspect(plan([shot('A',0,121,[ev(0)])]));self.assertEqual(r['long_intervals'][0]['frames'],121)
    def test_distinct_event_inside_long_shot(self):
        p=plan([shot('A',0,230,[ev(0),ev(115,'opened','latched','latch_visible',action='latch')])]);r=inspect(p);self.assertEqual(r['long_intervals'],[]);self.assertEqual(r['supported_declaration_frames'],[0,115])
    def test_repeat_even_renamed_crop_source(self):
        p=plan([shot('A',0,90,[ev(0)]),shot('B',90,180,[ev(90,action='zoom_detail')],source='another',view='crop')])
        r=inspect(p);self.assertEqual(r['supported_declaration_frames'],[0]);self.assertEqual(r['long_intervals'][0]['frames'],180)
    def test_camera_false_label_not_counted(self):
        p=plan([shot('A',0,180,[ev(0),ev(90,'opened','latched','latch_visible',kind='zoom_only')],view='zoom')]);r=inspect(p)
        self.assertEqual(r['supported_declaration_frames'],[0]);self.assertEqual(r['event_diagnostics'][-1]['status'],'NO_DECLARED_NEW_INFORMATION_CAMERA_OR_REPEAT_ONLY')
    def test_new_detail_crop_with_distinct_declaration(self):
        p=plan([shot('A',0,100,[ev(0)]),shot('B',100,190,[ev(100,'plain_surface','detail_visible','pattern_visible',kind='new_detail_reveal',action='examine')],view='crop')]);r=inspect(p)
        self.assertEqual(r['supported_declaration_frames'],[0,100]);self.assertEqual(r['long_intervals'],[]);self.assertFalse(r['render_authorized'])
    def test_unknown_missing_unsupported_and_same_state(self):
        p=plan([shot('A',0,190,[ev(0),ev(50,'opened','opened','other'),ev(90,'opened','latched','todo'),ev(110,'opened','latched','latch_visible',kind='mystery')])]);r=inspect(p)
        self.assertEqual(r['supported_declaration_frames'],[0]);self.assertEqual(r['long_intervals'][0]['status'],'UNKNOWN_METADATA_LONG_INTERVAL');self.assertEqual(r['unknown_shot_ids'],['a'])
    def test_explicit_unknown_no_events(self):
        r=inspect(plan([shot('A',0,200,[],source=None,view=None)]));self.assertEqual(r['long_intervals'][0]['status'],'UNKNOWN_METADATA_LONG_INTERVAL')
    def test_short_unknown_remains_unknown(self):
        self.assertEqual(inspect(plan([shot('A',0,60,[])]))['status'],'ADVISORY_METADATA_UNKNOWN')
    def test_gap_overlap_empty_tail(self):
        for rows,total in [([shot('A',0,90,[]),shot('B',91,150,[])],150),([shot('A',0,90,[]),shot('B',89,150,[])],150),([shot('A',0,90,[])],100),([],100),([shot('A',0,0,[])],100)]:
            with self.assertRaises(TimelineError):inspect(plan(rows,total))
    def test_duplicate_ids_event_clocks(self):
        for rows in ([shot('A',0,90,[]),shot('a',90,180,[])],[shot('A',0,90,[ev(20),ev(20)])],[shot('A',0,90,[ev(90)])]):
            with self.assertRaises(TimelineError):inspect(plan(rows))
    def test_exact_integer_clock_limit(self):
        for fps in (30.0,29.97,True,24):
            with self.assertRaises(TimelineError):inspect(plan([shot('A',0,100,[])],fps=fps))
        for limit in (121,0,60.0,True):
            with self.assertRaises(TimelineError):inspect(plan([shot('A',0,100,[])]),max_gap_frames=limit)
        self.assertEqual(inspect(plan([shot('A',0,100,[ev(0)])]),max_gap_frames=90)['long_intervals'][0]['frames'],100)
    def test_nonfinite_or_instruction_fields_rejected(self):
        p=plan([shot('A',0,90,[ev(0)])]);p['shots'][0]['events'][0]['subject_id']='execute now'
        with self.assertRaises(TimelineError):inspect(p)
        p=plan([shot('A',0,90,[ev(0)])]);p['shots'][0]['start_frame']=float('nan')
        with self.assertRaises(TimelineError):inspect(p)
    def test_same_payoff_changed_state_not_reset(self):
        p=plan([shot('A',0,150,[ev(0),ev(100,'opened','latched','opening')])]);self.assertEqual(inspect(p)['supported_declaration_frames'],[0])
    def test_omitted_semantic_metadata_is_unknown_not_bad_clock(self):
        p={'fps':30,'total_frames':150,'shots':[{'id':'A','start_frame':0,'end_frame_exclusive':150}]}
        self.assertEqual(inspect(p)['long_intervals'][0]['status'],'UNKNOWN_METADATA_LONG_INTERVAL')
        p['shots'][0]['events']=[{'frame':20}]
        self.assertEqual(inspect(p)['long_intervals'][0]['status'],'UNKNOWN_METADATA_LONG_INTERVAL')
    def test_unknown_ends_at_next_explicit_event(self):
        p=plan([shot('A',0,250,[{'frame':0},ev(60)])]);r=inspect(p)
        self.assertEqual(r['long_intervals'][0]['status'],'LONG_INTERVAL_WITHOUT_SUPPORTED_CHANGE')
        self.assertEqual(r['unknown_shot_ids'],['a'])
    def test_unknown_metadata_missing_source(self):
        r=inspect(plan([shot('A',0,130,[ev(0)],source=None)]));self.assertEqual(r['supported_declaration_frames'],[]);self.assertEqual(r['long_intervals'][0]['status'],'UNKNOWN_METADATA_LONG_INTERVAL')
if __name__=='__main__':unittest.main()

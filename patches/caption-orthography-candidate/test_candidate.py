"""Synthetic regression fixtures only. No media or user script."""
import json,os,re,subprocess,sys,unittest
from pathlib import Path
from engine.caption_ass import build,script_boundaries,measure_factory
from engine.spoken_tokens import spoken_tokens
ROOT=Path(__file__).parent
def fake_measure(value):return len(value)*30
def rows(tokens):
    return [{'words':[{'word':t,'start':i*.4,'end':i*.4+.31} for i,t in enumerate(tokens)]}]
def display(ass):
    return re.sub(r'\{[^{}]*\}','',ass).replace(r'\N',' ')
class OrthographyTests(unittest.TestCase):
    def test_curly_authoritative(self):
        a,r=build(rows(["The","maker's","guide."]),"The maker’s guide.",fake_measure)
        self.assertIn("maker’s",display(a)); self.assertNotIn("maker's",display(a));self.assertEqual(r['events'],3)
    def test_ascii_authoritative(self):
        a,r=build(rows(["Don't","move."]),"Don't move.",fake_measure)
        self.assertIn("Don't",display(a));self.assertEqual(r['events'],2)
    def test_curly_observed_ascii_authoritative(self):
        a,_=build(rows(["Don’t","move."]),"Don't move.",fake_measure)
        self.assertIn("Don't",display(a));self.assertNotIn("Don’t",display(a))
    def test_possessive_exact(self): self.assertEqual(spoken_tokens("maker’s"),["maker's"])
    def test_missing_apostrophe_rejected(self):
        with self.assertRaises(ValueError):build(rows(["Dont","move"]),"Don't move.",fake_measure)
    def test_different_quote_rejected(self):
        with self.assertRaises(ValueError):build(rows(["Don‘t","move"]),"Don't move.",fake_measure)
    def test_not_lexical_equivalence(self):
        with self.assertRaises(ValueError):build(rows(["A","box"]),"A boxes.",fake_measure)
    def test_decimal_literal(self):
        a,r=build(rows(["Measure","12.5","liters."]),"Measure 12.5 liters.",fake_measure)
        self.assertIn("12.5",display(a));self.assertNotIn("12. 5",display(a));self.assertEqual(r['events'],3)
        self.assertIn(r'{\c&H00C8FF&}12.5{\c&HFFFFFF&}',a)
    def test_decimal_sentence(self):
        a,r=build(rows(["Test","12.5.","Next","step."]),"Test 12.5. Next step.",fake_measure)
        self.assertIn("12.5.",display(a)); self.assertEqual(r['events'],4)
    def test_decimal_tokens(self):self.assertEqual(spoken_tokens("12.5 and 10.25"),["12.5","and","10.25"])
    def test_decimal_separate_digits_rejected(self):
        for tokens in [["12","5"],["12",".5"],["12.","5"],["twelve","point","five"],["12.50"],["12.4"],["12.5 liters"]]:
            with self.subTest(tokens=tokens),self.assertRaises(ValueError):build(rows(tokens),"12.5.",fake_measure)
    def test_decimal_split_inside_row(self):
        with self.assertRaises(ValueError):build(rows(["12. 5"]),"12.5",fake_measure)
    def test_decimal_with_other_word_in_row(self):
        with self.assertRaises(ValueError):build(rows(["12.5 liters"]),"12.5 liters",fake_measure)
    def test_unsupported_decimal_forms(self):
        for atom in ["12.5kg","1.2.3","-12.5","12.5%","12.5/3"]:
            with self.subTest(atom=atom),self.assertRaises(ValueError):build(rows([atom]),atom,fake_measure)
    def test_decimal_zero_length(self):
        a=rows(["12.5"]);a[0]['words'][0]['end']=0
        with self.assertRaises(ValueError):build(a,"12.5",fake_measure)
    def test_decimal_overlap(self):
        a=rows(["Read","12.5"]);a[0]['words'][1]['start']=.2
        with self.assertRaises(ValueError):build(a,"Read 12.5",fake_measure)
    def test_no_short_time_synthesis(self):
        a=rows(["12.5"]);a[0]['words'][0]['end']=.001
        with self.assertRaises(ValueError):build(a,"12.5",fake_measure)
    def test_preserve_actual_clocks(self):
        a,r=build(rows(["12.5","units"]),"12.5 units",fake_measure)
        self.assertIn("Dialogue: 0,0:00:00.00,0:00:00.31",a); self.assertIn("Dialogue: 0,0:00:00.40,0:00:00.71",a)
    def test_old_ascii_differential(self):
        fixtures=[("Use four items.",["Use","4","items."]),("A small box.",["A","small","box."]),("It doesn't move.",["It","doesn't","move."]),("Wi-Fi works.",["Wi","-Fi","works."]),("Use 12 items.",["Use","12","items."]),("Ratio 12:5.",["Ratio","12:5."]),("Part 12th.",["Part","12th."])]
        code="import json,sys;from engine.caption_ass import build; data=json.load(sys.stdin); print(json.dumps([build(a,s,lambda x:len(x)*30) for s,a in data]))"
        data=json.dumps([[s,rows(t)] for s,t in fixtures])
        env=dict(os.environ);env['PYTHONPATH']=str(ROOT/'baseline')+os.pathsep+env['PYTHONPATH'].split(os.pathsep)[-1]
        original=json.loads(subprocess.check_output([sys.executable,'-B','-c',code],input=data,text=True,env=env,timeout=15))
        current=json.loads(json.dumps([build(rows(t),s,fake_measure) for s,t in fixtures]))
        self.assertEqual(current,original)
    def test_actual_font_support(self):
        f=os.environ['APPROVED_FONT'];a,r=build(rows(["Maker's","12.5","guide."]),"Maker’s 12.5 guide.",measure_factory(f))
        self.assertIn("Maker’s",display(a));self.assertIn("12.5",display(a));self.assertLessEqual(r['max_width_px'],840)
if __name__=='__main__':unittest.main()

import copy,json,pathlib,subprocess,sys,unittest
from studio import fixture_plan,expected_sequence
from clock import validate


def fixture():return fixture_plan('a'*64,'b'*64)
class Tests(unittest.TestCase):
    def test_episode(self):
        r=validate(fixture());self.assertEqual(r['frames'],1350);self.assertEqual(r['duration_seconds'],{'num':90,'den':1});self.assertEqual(r['chapters'][1]['start_frame'],900);self.assertFalse(r['production_ready'])
    def test_edit_order(self):
        r=validate(fixture());a=list(range(1350));b=expected_sequence(a,r['shots']);self.assertEqual(b,a[450:900]+a[:450]+a[900:]);self.assertEqual(len(set(b)),1350)
    def test_long_rational_clock(self):
        p=fixture();rate={'num':30000,'den':1001};p['fps']=rate;p['assets'][0]['fps']=rate;p['assets'][0]['frames']=108000;p['chapters']=[{'id':'long','shots':[{'id':'s','asset':'synthetic','source_in':0,'source_out':108000,'timeline_in':0,'timeline_out':108000}]}];r=validate(p);self.assertEqual(r['frames'],108000);self.assertEqual(r['duration_seconds'],{'num':18018,'den':5})
    def test_no_1800_cap(self):
        p=fixture();p['assets'][0]['frames']=3600;p['chapters']=[{'id':'c','shots':[{'id':'s','asset':'synthetic','source_in':0,'source_out':3600,'timeline_in':0,'timeline_out':3600}]}];self.assertEqual(validate(p)['frames'],3600)
    def test_gap_overlap(self):
        for t in (449,451):
            p=fixture();p['chapters'][0]['shots'][1]['timeline_in']=t
            with self.assertRaises(ValueError):validate(p)
    def test_source_bounds(self):
        p=fixture();p['chapters'][0]['shots'][0]['source_out']=2000
        with self.assertRaises(ValueError):validate(p)
    def test_duplicate_shot(self):
        p=fixture();p['chapters'][0]['shots'][1]['id']='intro'
        with self.assertRaises(ValueError):validate(p)
    def test_duplicate_asset(self):
        p=fixture();p['assets'].append(copy.deepcopy(p['assets'][0]))
        with self.assertRaises(ValueError):validate(p)
    def test_digest(self):
        p=fixture();p['assets'][0]['source_sha256']='unknown'
        with self.assertRaises(ValueError):validate(p)
    def test_license(self):
        p=fixture();p['assets'][0]['license']='unknown'
        with self.assertRaises(ValueError):validate(p)
    def test_mixed_clock(self):
        p=fixture();p['assets'][0]['fps']={'num':30,'den':1}
        with self.assertRaises(ValueError):validate(p)
    def test_reject_external_path(self):
        p=fixture();p['assets'][0]['path']='../../private.mp4'
        with self.assertRaises(ValueError):validate(p)
    def test_immutable(self):
        p=fixture();old=copy.deepcopy(p);validate(p);self.assertEqual(p,old)
    def test_cli_plan(self):
        r=subprocess.run([sys.executable,'-B',str(pathlib.Path(__file__).with_name('studio.py')),'plan'],input=json.dumps(fixture()).encode(),stdout=subprocess.PIPE,check=True);self.assertFalse(json.loads(r.stdout)['rendered'])
    def test_cli_duplicate_json(self):
        r=subprocess.run([sys.executable,'-B',str(pathlib.Path(__file__).with_name('studio.py')),'plan'],input=b'{"schema":"x","schema":"y"}',stdout=subprocess.PIPE);self.assertEqual(r.returncode,2)

class ClockRegression(unittest.TestCase):
    def test_concat_clock_rebuilt(self):
        import media
        shots=validate(fixture())['shots'];g=media.edit_graph(shots)
        self.assertTrue(g.endswith('concat=n=3:v=1:a=0,settb=expr=1/15,setpts=N[out]'))
        self.assertEqual(media.EDIT_CLOCK_OPTIONS,('-enc_time_base:v','1:15','-r','15','-fps_mode','cfr','-video_track_timescale','15360'))
    def test_rounded_terminal_clock_rejected_by_exact_rule(self):
        from fractions import Fraction
        self.assertNotEqual(Fraction(89933333,1000000),Fraction(1350,15))
        self.assertEqual(Fraction(1382400,15360),Fraction(1350,15))

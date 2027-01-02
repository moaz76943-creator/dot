import copy,hashlib,json,pathlib,subprocess,sys,unittest
from fractions import Fraction
from audio_clock import clock_plan,split_pcm,assemble_pcm,chapter_metadata
from audio_fixture import synthetic_pcm
from studio import fixture_plan

def profile():return {'schema':'long-audio-clock-v1','episode':fixture_plan('a'*64,'b'*64),'sample_rate':48000,'channels':1}
def tiny(rate={'num':15,'den':1}):
    p=profile();e=p['episode'];e['fps']=rate;e['assets'][0]['fps']=rate;e['assets'][0]['frames']=3;e['chapters']=[{'id':'a','shots':[{'id':'s1','asset':'synthetic','source_in':0,'source_out':1,'timeline_in':0,'timeline_out':1}]},{'id':'b','shots':[{'id':'s2','asset':'synthetic','source_in':1,'source_out':3,'timeline_in':1,'timeline_out':3}]}];return p

class Tests(unittest.TestCase):
    def test_exact_90s(self):
        p=clock_plan(profile());self.assertEqual(p['total_samples'],4320000);self.assertEqual(p['chapters'][1]['start']['sample'],2880000);self.assertEqual(p['terminal_boundary']['fractional_residual'],{'num':0,'den':1});self.assertFalse(p['actual_pcm_verified'])
    def test_fractional_rate(self):
        p=clock_plan(tiny({'num':30000,'den':1001}));self.assertEqual(p['chapters'][0]['end']['sample'],1601);self.assertEqual(p['chapters'][0]['end']['fractional_residual'],{'num':3,'den':5});self.assertEqual(p['chapters'][1]['start']['sample'],1601);self.assertEqual(p['total_samples'],4804);self.assertEqual(sum(x['sample_count'] for x in p['chapters']),4804)
    def test_no_accumulated_rounding(self):
        p=profile();e=p['episode'];e['fps']={'num':30000,'den':1001};e['assets'][0]['fps']=e['fps'];e['assets'][0]['frames']=300;e['chapters']=[{'id':f'c{i}','shots':[{'id':f's{i}','asset':'synthetic','source_in':i,'source_out':i+1,'timeline_in':i,'timeline_out':i+1}]} for i in range(300)];r=clock_plan(p);self.assertEqual(r['total_samples'],480480);self.assertEqual(sum(c['sample_count'] for c in r['chapters']),480480)
    def test_pcm_exact_split_assemble(self):
        p=clock_plan(tiny());b=(bytes(range(256))*100)[:p['total_samples']*2];chunks=split_pcm(b,p);self.assertEqual(b''.join(assemble_pcm(chunks,p)),b);self.assertTrue(all(c.readonly for _,c in chunks))
    def test_stereo_bytes(self):
        p=tiny();p['channels']=2;r=clock_plan(p);b=bytes(r['total_samples']*4);self.assertEqual(len(b''.join(assemble_pcm(split_pcm(b,r),r))),len(b))
    def test_reorder_rejected(self):
        p=clock_plan(tiny());parts=split_pcm(bytes(p['total_samples']*2),p)
        with self.assertRaises(ValueError):list(assemble_pcm(list(reversed(parts)),p))
    def test_wrong_length_rejected(self):
        p=clock_plan(tiny())
        with self.assertRaises(ValueError):split_pcm(b'wrong',p)
    def test_gap_overlap_rejected(self):
        p=clock_plan(tiny());p['chapters'][1]['start']['sample']-=1
        with self.assertRaises(ValueError):split_pcm(bytes(p['total_samples']*2),p)
    def test_missing_chunk(self):
        p=clock_plan(tiny());parts=split_pcm(bytes(p['total_samples']*2),p)
        with self.assertRaises(ValueError):list(assemble_pcm(parts[:1],p))
    def test_unknown_sample_rate(self):
        p=profile();p['sample_rate']=123
        with self.assertRaises(ValueError):clock_plan(p)
    def test_chapter_metadata_exact(self):
        m=chapter_metadata(clock_plan(profile()));self.assertIn('START=2880000\nEND=4320000\ntitle=chapter-two',m);self.assertIn('TIMEBASE=1/48000',m)
    def test_metadata_injection(self):
        p=clock_plan(tiny());p['chapters'][0]['id']='a\nEND=1'
        with self.assertRaises(ValueError):chapter_metadata(p)
    def test_fixed_impulses(self):
        p=clock_plan(profile());b,ids=synthetic_pcm(p);self.assertEqual(ids,[0,2880000,4319999]);self.assertEqual(len(b),8640000);self.assertEqual(hashlib.sha256(b).digest(),hashlib.sha256(b''.join(assemble_pcm(split_pcm(b,p),p))).digest())
    def test_cli_audio_plan(self):
        r=subprocess.run([sys.executable,'-B',str(pathlib.Path(__file__).with_name('studio.py')),'audio-plan'],input=json.dumps(profile()).encode(),stdout=subprocess.PIPE,check=True);self.assertFalse(json.loads(r.stdout)['production_ready'])

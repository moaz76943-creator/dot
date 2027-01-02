import unittest,json,subprocess,sys,pathlib
from asset_budget import advise_assets

def fixture():
    return {'schema':'asset-budget-v1','budget_bundled_bytes':120,'allowed_assets':['local/start.json','packs/extra.webp'],'required_offline':['local/start.json'],'required_online':['packs/extra.webp'],'assets':[{'path':'local/start.json','bytes':120,'sha256':'a'*64,'placement':'bundled'},{'path':'packs/extra.webp','bytes':900,'sha256':'b'*64,'placement':'remote'}]}

class Tests(unittest.TestCase):
    def test_exact_budget(self):
        p=advise_assets(fixture());self.assertEqual(p['status'],'PLAN_CONSISTENT_UNVERIFIED');self.assertEqual(p['declared_bundled_bytes'],120);self.assertFalse(p['production_ready'])
    def test_custom_budget(self):
        f=fixture();f['budget_bundled_bytes']=119;self.assertEqual(advise_assets(f)['status'],'HOLD_MANIFEST_CONFLICT')
    def test_offline_remote(self):
        f=fixture();f['assets'][0]['placement']='remote';self.assertEqual(advise_assets(f)['offline_required_remote_only'],['local/start.json'])
    def test_missing(self):
        f=fixture();f['assets'].pop();self.assertEqual(advise_assets(f)['missing_required_assets'],['packs/extra.webp'])
    def test_unknown_asset(self):
        f=fixture();f['assets'][0]['path']='extra/new.png';self.assertEqual(advise_assets(f)['unexpected_assets'],['extra/new.png'])
    def test_unsafe_identifier(self):
        f=fixture();f['assets'][0]['path']='local/../start.json'
        with self.assertRaises(ValueError):advise_assets(f)
    def test_duplicate_case(self):
        f=fixture();f['allowed_assets'].append('LOCAL/start.json')
        with self.assertRaises(ValueError):advise_assets(f)
    def test_no_ambiguous_overlap(self):
        f=fixture();f['required_online'].append('local/start.json')
        with self.assertRaises(ValueError):advise_assets(f)
    def test_not_verified(self):
        p=advise_assets(fixture());self.assertFalse(p['manifest_hashes_verified']);self.assertFalse(p['remote_availability_verified']);self.assertFalse(p['offline_behavior_verified'])
    def test_negative_bytes(self):
        f=fixture();f['assets'][0]['bytes']=-1
        with self.assertRaises(ValueError):advise_assets(f)
    def test_cli(self):
        r=subprocess.run([sys.executable,'-B',str(pathlib.Path(__file__).with_name('asset_budget.py'))],input=json.dumps(fixture()).encode(),stdout=subprocess.PIPE,check=True);self.assertEqual(json.loads(r.stdout)['status'],'PLAN_CONSISTENT_UNVERIFIED')

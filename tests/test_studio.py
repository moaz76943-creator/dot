import json,subprocess,sys,tempfile,unittest,hashlib
from pathlib import Path
import studio
class Tests(unittest.TestCase):
 def test_source_pins(self):self.assertGreater(studio.source_check(),180)
 def test_traversal_is_rejected(self):
  with self.assertRaises(ValueError):studio.safe_existing('studio/projects/../../README.md')
 def test_duplicate_and_nonfinite_json(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/'x.json'
   for b in [b'{"x":0,"x":1}',b'{"x":NaN}']:
    p.write_bytes(b)
    with self.assertRaises(ValueError):studio.load_json(p)
 def test_duplicate_job_and_invalid_id(self):
  with tempfile.TemporaryDirectory(dir=studio.STUDIO/'jobs') as tmp:
   with self.assertRaises(FileExistsError):studio.claim_job(Path(tmp).name)
  with self.assertRaises(ValueError):studio.claim_job('../evil')
 def test_recipe_actual_cli_plan_and_invalid_sha(self):
  # Data-only test: image suffix on bytes never rendered or claimed reviewed beyond fixture.
  with tempfile.TemporaryDirectory(dir=studio.STUDIO/'projects',prefix='unit-') as tmp:
   d=Path(tmp);assets={}
   for i in range(10):
    p=d/f'asset{i}.png';p.write_bytes(f'synthetic-test-{i}'.encode())
    assets[str(i)]={'path':str(p.relative_to(studio.ROOT)),'sha256':studio.sha(p),'rights':'original_generated','review':'owner_rules_checked'}
   beats=[{'motion':'state','end':2,'title':'Hook','a':'0','b':'1'}]
   for i in range(1,9):
    beats.append({'motion':'state','end':2+i*3,'title':f'Beat {i}','a':str(i),'b':str(i+1)})
   recipe={'id':'fixture_plan','topic':'Synthetic only','source':'https://example.invalid/fixture','hook':'Example test hook','duration':26,'assets':assets,'beats':beats}
   p=d/'recipe.json';p.write_text(json.dumps(recipe))
   cmd=[sys.executable,str(studio.ROOT/'studio.py'),'plan',str(p)]
   r=subprocess.run(cmd,capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(json.loads(r.stdout)['status'],'PLAN_STRUCTURAL_PASS')
   recipe['assets']['0']['sha256']='0'*64;p.write_text(json.dumps(recipe));r=subprocess.run(cmd,capture_output=True,text=True);self.assertEqual(r.returncode,2)
 def test_unsafe_absolute_asset_path_rejected(self):
  with tempfile.TemporaryDirectory(dir=studio.STUDIO/'projects',prefix='unit-') as tmp:
   p=Path(tmp)/'recipe.json';p.write_text(json.dumps({'assets':{'x':{'path':'/etc/passwd'}},'beats':[],'duration':26,'source':'https://example.invalid/fixture'}))
   with self.assertRaises(ValueError):studio.recipe_plan(p)
 def test_no_runtime_doctor_hold(self):
  p=subprocess.run([sys.executable,str(studio.ROOT/'studio.py'),'doctor'],capture_output=True,text=True)
  self.assertEqual(p.returncode,2);self.assertFalse(json.loads(p.stdout)['visual_preflight_ready'])
if __name__=='__main__':unittest.main()

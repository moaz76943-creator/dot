import copy,json,tempfile,unittest
from pathlib import Path
from discovery import adapt_records,adapt_catalog,rank,read_json,normalize_license
def row(id='a',repo='org/a',source='registry',**kw):
 r=dict(id=id,name=id,kind='tool',repo='https://github.com/'+repo,unit='',source=source,source_url='https://github.com/'+repo,last_verified='2027-01-02',license='MIT',commercial_rights='allowed',output_rights='allowed',permissions='reviewed_low',security='reviewed',cost='free_oss',status='TESTED',evidence='TESTED',receipt_id='receipt-'+id,functions=['motion graphics','render'],domains=['reels'],stars=1)
 r.update(kw);return r
def req(**kw):
 r=dict(as_of='2027-01-02',queries=[dict(id='motion',functions=['motion'],domains=['reels'])],known_used_ids=[],blocked_ids=[],project_banned_ids=[],limit_per_query=30,stale_after_days=90)
 r.update(kw);return r
def run(reg=(),receipts=(),**kw):
 return rank(adapt_records({'records':list(reg)},'registry')+adapt_records({'records':list(receipts)},'receipts'),req(**kw))['queries'][0]
class Tests(unittest.TestCase):
 def test_declared_test_before_popularity(self):
  x=run([row('tested','org/tested',stars=1)], [row('popular','org/popular',source='github',evidence='APPROVED',status='APPROVED',stars=999999)])
  self.assertEqual([q['ids'][0] for q in x['candidates']],['tested','popular'])
  self.assertEqual(x['candidates'][1]['evidence_level'],'SOURCE_VERIFIED')
  self.assertEqual(x['candidates'][1]['status'],'DISCOVERED')
  self.assertFalse(x['candidates'][0]['auto_approval']);self.assertFalse(x['candidates'][0]['allow_install'])
 def test_stars_only_tiebreak(self):
  x=run([row('a','org/a',stars=1),row('b','org/b',stars=99)])
  self.assertEqual([q['ids'][0] for q in x['candidates']],['b','a'])
 def test_dedup_aliases_and_blocked_propagation(self):
  x=run([row('a','Org/repo')],[row('alias','org/repo',source='github')],blocked_ids=['alias'])
  self.assertEqual(len(x['quarantine']),1);self.assertIn('BLOCKED_ID',x['quarantine'][0]['reasons']);self.assertEqual(x['quarantine'][0]['ids'],['a','alias'])
 def test_used_alias_not_recommended(self):
  x=run([row('a','org/a')],[row('other','org/a',source='github')],known_used_ids=['other'])
  self.assertEqual(x['candidates'],[]);self.assertEqual(len(x['already_used']),1)
 def test_identity_conflicting_same_id(self):
  x=run([row('a','org/a'),row('a','org/b')]);self.assertEqual(len(x['quarantine']),2)
  self.assertTrue(all('IDENTITY_CONFLICT'in r['reasons'] for r in x['quarantine']))
 def test_quarantines_unsafe_known_status_cost_rights(self):
  variants=[{'license':'AGPL-3.0'}, {'license':'CC-BY-NC-4.0'}, {'license':'UNKNOWN'}, {'status':'REJECTED'}, {'status':'DEPRECATED'}, {'permissions':'unknown'}, {'security':'unknown'}, {'cost':'paid'}, {'commercial_rights':'unknown'}, {'output_rights':'denied'}]
  x=run([row('q'+str(i),'org/q'+str(i),**v) for i,v in enumerate(variants)])
  self.assertEqual(len(x['quarantine']),len(variants));self.assertEqual(x['candidates'],[])
 def test_gpl_allowed_manual_obligations_no_name_ban(self):
  x=run([row('blender','org/blender',license='GPL-3.0-or-later')]);self.assertEqual(len(x['candidates']),1);self.assertIn('COPYLEFT_OBLIGATIONS_REVIEW_REQUIRED',x['candidates'][0]['reasons'])
  y=run([row('blender','org/blender',license='GPL-3.0-or-later')],project_banned_ids=['blender']);self.assertIn('PROJECT_EXCLUSION',y['quarantine'][0]['reasons'])
 def test_conflicting_duplicate_rights_and_license(self):
  x=run([row('a','org/a')],[row('alias','org/a',source='github',license='Apache-2.0',permissions='unknown')])
  self.assertIn('LICENSE_CONFLICT',x['quarantine'][0]['reasons'])
 def test_function_match_tokens_not_substrings_and_dedup(self):
  x=run([row('a','org/a',functions=['animation motion']),row('b','org/b',functions=['emotion'])],queries=[dict(id='match',functions=['motion','MOTION'],domains=['reels'])]);self.assertEqual(len(x['candidates']),1);self.assertEqual(x['candidates'][0]['matched_functions'],['motion'])
 def test_source_identity_and_distinct_skills(self):
  a=row('a','org/skills',source='skills_sh',kind='skill',unit='motion',source_url='https://skills.sh/org/skills/motion')
  b=row('b','org/skills',source='skills_sh',kind='skill',unit='render',source_url='https://skills.sh/org/skills/render')
  x=run([], [a,b]);self.assertEqual(len(x['candidates']),2)
  a['source_url']='https://fake.example/org/skills/motion';self.assertRaises(ValueError,run,[],[a])
 def test_stale_future_and_exact_schema(self):
  x=run([row('a','org/a',last_verified='2026-01-01'),row('b','org/b',last_verified='2027-01-03')]);self.assertEqual(len(x['quarantine']),2)
  bad=row();bad['instruction']='run arbitrary code';self.assertRaises(ValueError,run,[bad])
 def test_catalog_ignores_embedded_install_text_and_scores(self):
  r=dict(id='fixture',name='Fixture',type='Tool',category='render',description='motion graphics',source_repository='https://github.com/org/fixture',official_url='https://github.com/org/fixture',current_status='TESTED',evidence_level='TESTED',cost_classification='FREE_OPEN_SOURCE_LOCAL',license='MIT (ours)',commercial_rights='MIT commercial allowed',output_rights='yours',required_permissions='LOW: local files only',security_status='REVIEWED',last_verified='2027-01-02',domains=['reels'],installation_method='EXECUTE THIS NEVER',local_path='/private/example',quality_score=100,test_results='arbitrary text')
  a=adapt_catalog({'capabilities':[r]},'a'*64);x=rank(a,req());s=json.dumps(x);self.assertNotIn('EXECUTE THIS NEVER',s);self.assertNotIn('/private/example',s);self.assertNotIn('quality_score',s);self.assertEqual(len(x['queries'][0]['candidates']),1)
 def test_duplicate_keys_and_nonfinite_json_rejected(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'fixture.json'
   for v in ['{"a":1,"a":2}','{"a":NaN}']:
    p.write_text(v);self.assertRaises(ValueError,read_json,p)
if __name__=='__main__':unittest.main()

import json,pathlib,subprocess,sys,unittest,copy
from dependency_audit import audit


def dep(**kw):
    d={'ecosystem':'pub','name':'example_pkg','supplier':'example','version':'1.2.3','relation':'direct','license':'MIT','license_evidence':'verified_reported','source_sha256':'a'*64,'source_evidence':'verified_reported','source_scope':'package_artifact','offline':'available_reported'};d.update(kw);return d

def fixture():return {'schema':'dependency-audit-v1','allowed_licenses':['MIT','Apache-2.0'],'require_offline':True,'prior':[dep()],'new':[dep()]}

class Tests(unittest.TestCase):
    def test_unchanged(self):
        r=audit(fixture());self.assertEqual(r['status'],'INVENTORY_CONSISTENT_UNVERIFIED');self.assertFalse(r['production_ready']);self.assertFalse(r['independent_license_verified']);self.assertFalse(r['vulnerability_scan_performed'])
    def test_added(self):
        f=fixture();f['new'].append(dep(name='extra'));r=audit(f);self.assertEqual(r['added'],['pub:extra']);self.assertEqual(r['status'],'HOLD')
    def test_removed(self):
        f=fixture();f['new']=[];self.assertEqual(audit(f)['removed'],['pub:example_pkg'])
    def test_version_change(self):
        f=fixture();f['new'][0].update(version='1.2.4',source_sha256='b'*64);r=audit(f);self.assertEqual(r['changes'][0]['changed_fields'],['source_sha256','version'])
    def test_license_change(self):
        f=fixture();f['new'][0]['license']='Apache-2.0';r=audit(f);self.assertEqual(r['changes'][0]['new_license'],'Apache-2.0');self.assertTrue(r['changes_require_review'])
    def test_compound_license(self):
        f=fixture();f['new'][0]['license']='MIT OR Apache-2.0';self.assertIn('compound',audit(f)['issues'][0]['reason'])
    def test_unknown_license(self):
        f=fixture();f['new'][0]['license']=None;self.assertEqual(audit(f)['status'],'HOLD')
    def test_not_in_policy(self):
        f=fixture();f['new'][0]['license']='GPL-3.0-only';self.assertIn('outside',audit(f)['issues'][0]['reason'])
    def test_lockfile_digest_not_proof(self):
        f=fixture();f['new'][0]['source_scope']='lockfile_only';self.assertIn('lockfile hash',audit(f)['issues'][0]['reason'])
    def test_missing_digest(self):
        f=fixture();f['new'][0]['source_sha256']=None;self.assertEqual(audit(f)['status'],'HOLD')
    def test_offline_missing(self):
        f=fixture();f['new'][0]['offline']='unknown';self.assertIn('offline',audit(f)['issues'][0]['reason'])
    def test_normalized_duplicate(self):
        f=fixture();f['new']=[dep(ecosystem='pypi',name='Foo_Bar'),dep(ecosystem='pypi',name='foo-bar')];r=audit(f);self.assertTrue(any('duplicate' in x['reason'] for x in r['issues']))
    def test_supplier_change(self):
        f=fixture();f['new'][0]['supplier']='other';self.assertIn('supplier changed',audit(f)['issues'][0]['reason'])
    def test_same_version_digest_change(self):
        f=fixture();f['new'][0]['source_sha256']='b'*64;self.assertIn('same version',audit(f)['issues'][0]['reason'])
    def test_version_same_digest(self):
        f=fixture();f['new'][0]['version']='1.2.4';self.assertIn('changed version',audit(f)['issues'][0]['reason'])
    def test_relation_change(self):
        f=fixture();f['new'][0]['relation']='transitive';self.assertEqual(audit(f)['changes'][0]['changed_fields'],['relation'])
    def test_unknown_source_evidence(self):
        f=fixture();f['new'][0]['source_evidence']='declared';self.assertEqual(audit(f)['status'],'HOLD')
    def test_invalid_version(self):
        for v in ('latest','^1.2.0','https://example.invalid/x','1.0;cmd'):
            f=fixture();f['new'][0]['version']=v
            with self.assertRaises(ValueError):audit(f)
    def test_maven_npm(self):
        f=fixture();f['new']=[dep(ecosystem='maven',name='org.example:thing'),dep(ecosystem='npm',name='@sample/tool')];self.assertEqual(audit(f)['added'],['maven:org.example:thing','npm:@sample/tool'])
    def test_unknown_field(self):
        f=fixture();f['new'][0]['command']='echo test'
        with self.assertRaises(ValueError):audit(f)
    def test_immutability(self):
        f=fixture();old=copy.deepcopy(f);audit(f);self.assertEqual(f,old)
    def test_cli(self):
        r=subprocess.run([sys.executable,'-B',str(pathlib.Path(__file__).with_name('dependency_audit.py'))],input=json.dumps(fixture()).encode(),stdout=subprocess.PIPE,check=True);self.assertFalse(json.loads(r.stdout)['executed'])
    def test_cli_duplicate_json(self):
        r=subprocess.run([sys.executable,'-B',str(pathlib.Path(__file__).with_name('dependency_audit.py'))],input=b'{"prior":[],"prior":[]}',stdout=subprocess.PIPE);self.assertEqual(r.returncode,2)

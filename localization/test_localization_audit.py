import json,pathlib,subprocess,sys,unittest
from localization_audit import audit,placeholders


def fixture(include_ar=True):
    en={'@@locale':'en','greeting':'Hello {name}','count':'Count: {count, number}',"literal":"Write '{x}' and don''t forget.",'@greeting':{'placeholders':{'name':{'type':'String'}}},'@count':{'placeholders':{'count':{'type':'int'}}}}
    de={'@@locale':'de','greeting':'Hallo {name}','count':'Anzahl: {count, number}','literal':"Schreibe '{x}'.",'@greeting':{'placeholders':{'name':{'type':'String'}}},'@count':{'placeholders':{'count':{'type':'int'}}}}
    ar={'@@locale':'ar','greeting':'مرحباً {name}','count':'العدد: {count, number}','literal':"اكتب '{x}'.",'@greeting':{'placeholders':{'name':{'type':'String'}}},'@count':{'placeholders':{'count':{'type':'int'}}}}
    return {'schema':'localization-audit-v1','base_locale':'en','required_locales':['en','de','ar'] if include_ar else ['en','de'],'fallback':{'de':'en','ar':'en'} if include_ar else {'de':'en'},'catalogs':{'en':en,'de':de,'ar':ar} if include_ar else {'en':en,'de':de}}


def row(result,locale):return next(x for x in result['locales'] if x['locale']==locale)

class Tests(unittest.TestCase):
    def test_en_de_consistency(self):
        d=audit(fixture(False));self.assertEqual(d['status'],'INVENTORY_CONSISTENT_UNVERIFIED');self.assertFalse(d['production_ready']);self.assertFalse(d['translation_quality_verified'])
    def test_ar_rtl_hold(self):
        d=audit(fixture());self.assertEqual(d['status'],'HOLD');self.assertIn('RTL layout/visual review unsupported',row(d,'ar')['issues'])
    def test_missing_key(self):
        f=fixture();del f['catalogs']['de']['literal'];self.assertEqual(row(audit(f),'de')['missing_keys'],['literal'])
    def test_extra_key(self):
        f=fixture();f['catalogs']['de']['extra']='Extra';self.assertEqual(row(audit(f),'de')['extra_keys'],['extra'])
    def test_placeholder_name(self):
        f=fixture();f['catalogs']['de']['greeting']='Hallo {person}';self.assertIn('greeting: placeholder names/formats differ',row(audit(f),'de')['issues'])
    def test_placeholder_format(self):
        f=fixture();f['catalogs']['de']['count']='Anzahl: {count}';self.assertIn('count: placeholder names/formats differ',row(audit(f),'de')['issues'])
    def test_metadata_type(self):
        f=fixture();f['catalogs']['de']['@count']['placeholders']['count']['type']='double';self.assertIn('count: declared placeholder types differ/missing',row(audit(f),'de')['issues'])
    def test_bad_type(self):
        f=fixture();f['catalogs']['de']['@count']['placeholders']['count']['type']='Mystery'
        with self.assertRaises(ValueError):audit(f)
    def test_type_format_incompatible(self):
        f=fixture();f['catalogs']['de']['@count']['placeholders']['count']['type']='String';self.assertIn('count: incompatible type and format count',row(audit(f),'de')['issues'])
    def test_escaped_brace(self):self.assertEqual(placeholders("'{literal}' {name} don''t '}'"),({'name':'bare'},None))
    def test_ordinary_apostrophe(self):self.assertEqual(placeholders("don't {name}"),({'name':'bare'},None))
    def test_bad_braces(self):
        for m in ('{x','x}',"'{x}",'{{x}}'):
            self.assertIsNotNone(placeholders(m)[1])
    def test_plural_select(self):
        for m in ('{n, plural, one {one} other {many}}','{gender, select, other {text}}','{count, selectordinal, other {x}}'):
            self.assertIn('unsupported',placeholders(m)[1])
    def test_bad_fallback(self):
        f=fixture();f['fallback']={'de':'ar','ar':'de'};self.assertIn('fallback missing/unknown/cyclic',row(audit(f),'de')['issues'])
    def test_required_missing(self):
        f=fixture();del f['catalogs']['ar'];self.assertIn('required catalog absent',row(audit(f),'ar')['issues'])
    def test_invalid_type(self):
        f=fixture();f['catalogs']['en']['greeting']=['a']
        with self.assertRaises(ValueError):audit(f)
    def test_duplicate_json(self):
        r=subprocess.run([sys.executable,'-B',str(pathlib.Path(__file__).with_name('localization_audit.py'))],input=b'{"catalogs":{"en":{"x":"a","x":"b"}}}',stdout=subprocess.PIPE);self.assertEqual(r.returncode,2);self.assertEqual(json.loads(r.stdout)['status'],'HOLD_INVALID_PROFILE')
    def test_custom_format_metadata(self):
        f=fixture();f['catalogs']['de']['@count']['placeholders']['count']['format']='currency'
        with self.assertRaises(ValueError):audit(f)
    def test_input_immutable(self):
        f=fixture();old=json.dumps(f);audit(f);self.assertEqual(json.dumps(f),old)
    def test_cli_valid(self):
        r=subprocess.run([sys.executable,'-B',str(pathlib.Path(__file__).with_name('localization_audit.py'))],input=json.dumps(fixture()).encode(),stdout=subprocess.PIPE,check=True);self.assertEqual(json.loads(r.stdout)['status'],'HOLD')

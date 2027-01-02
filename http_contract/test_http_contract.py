import copy,json,pathlib,subprocess,sys,unittest
from http_contract import verify


def fixture():
    return {'schema':'http-contract-fixture-v1','contract':{'method':'GET','statuses':{'200':{'media_type':'application/json','body_schema':{'type':'object','properties':{'id':{'type':'integer','min':1,'max':100},'labels':{'type':'array','max_items':3,'items':{'type':'string','max_length':12}}},'required':['id','labels']}},'404':{'media_type':'application/problem+json','body_schema':{'type':'object','properties':{'code':{'type':'enum','values':['NOT_FOUND']},'message':{'type':'enum','values':['Item not found.']},'retryable':{'type':'boolean'}},'required':['code']}}}},'response':{'status':200,'headers':[['Content-Type','application/json; charset=utf-8']],'body_utf8':'{"id":7,"labels":["example"]}'}}


def error_fixture():
    f=fixture();f['response']={'status':404,'headers':[['content-type','application/problem+json']],'body_utf8':'{"code":"NOT_FOUND","message":"Item not found.","retryable":false}'};return f

class Tests(unittest.TestCase):
    def test_valid(self):
        r=verify(fixture());self.assertEqual(r['status'],'FIXTURE_CONSISTENT_UNVERIFIED');self.assertFalse(r['network_called']);self.assertFalse(r['production_ready'])
    def test_status(self):
        f=fixture();f['response']['status']=201;self.assertIn('UNEXPECTED_STATUS',verify(f)['issues'])
    def test_media_type(self):
        f=fixture();f['response']['headers'][0][1]='text/html';self.assertIn('CONTENT_TYPE_MISMATCH',verify(f)['issues'])
    def test_missing_content_type(self):
        f=fixture();f['response']['headers']=[];self.assertIn('CONTENT_TYPE_MISSING',verify(f)['issues'])
    def test_duplicate_header(self):
        f=fixture();f['response']['headers'].append(['content-type','application/json']);self.assertIn('DUPLICATE_HEADER',verify(f)['issues'])
    def test_sensitive_header_not_echoed(self):
        f=fixture();f['response']['headers'].append(['Set-Cookie','synthetic-placeholder']);r=verify(f);self.assertIn('SENSITIVE_HEADER_UNSUPPORTED',r['issues']);self.assertNotIn('synthetic-placeholder',json.dumps(r))
    def test_header_injection(self):
        f=fixture();f['response']['headers'][0][1]+='\r\nX: synthetic';self.assertEqual(verify(f)['issues'],['MALFORMED_HEADER'])
    def test_body_duplicate(self):
        f=fixture();f['response']['body_utf8']='{"id":7,"id":8,"labels":[]}';self.assertIn('BODY_JSON_INVALID',verify(f)['issues'])
    def test_missing_field(self):
        f=fixture();f['response']['body_utf8']='{"id":7}';self.assertIn('REQUIRED_BODY_FIELDS_MISSING',verify(f)['issues'])
    def test_type(self):
        f=fixture();f['response']['body_utf8']='{"id":true,"labels":[]}';self.assertIn('BODY_TYPE_MISMATCH',verify(f)['issues'])
    def test_range(self):
        f=fixture();f['response']['body_utf8']='{"id":0,"labels":[]}';self.assertIn('INTEGER_RANGE',verify(f)['issues'])
    def test_array_bound(self):
        f=fixture();f['response']['body_utf8']='{"id":7,"labels":["a","b","c","d"]}';self.assertIn('ARRAY_LIMIT',verify(f)['issues'])
    def test_body_bound(self):
        f=fixture();f['response']['body_utf8']=' '*65537;self.assertIn('BODY_SIZE_LIMIT',verify(f)['issues'])
    def test_encoding(self):
        f=fixture();f['response']['headers'].append(['Content-Encoding','gzip']);self.assertIn('ENCODING_UNSUPPORTED',verify(f)['issues'])
    def test_utf8_length(self):
        f=fixture();f['response']['body_utf8']='{"id":7,"labels":["مرحبا"]}';f['response']['headers'].append(['Content-Length',str(len(f['response']['body_utf8']))]);self.assertIn('CONTENT_LENGTH_MISMATCH',verify(f)['issues'])
    def test_204_empty(self):
        f=fixture();f['contract']['statuses']['204']={'media_type':'none','body_schema':None};f['response']={'status':204,'headers':[],'body_utf8':''};self.assertEqual(verify(f)['issues'],[]);f['response']['body_utf8']='{}';self.assertIn('BODY_FORBIDDEN',verify(f)['issues'])
    def test_head_metadata_length(self):
        f=fixture();f['contract']={'method':'HEAD','statuses':{'200':{'media_type':'none','body_schema':None}}};f['response']={'status':200,'headers':[['Content-Length','123'],['Content-Type','application/json']],'body_utf8':''};self.assertEqual(verify(f)['issues'],[])
    def test_valid_error(self):self.assertEqual(verify(error_fixture())['issues'],[])
    def test_error_detail_redacted(self):
        f=error_fixture();f['response']['body_utf8']='{"code":"NOT_FOUND","stack_trace":"synthetic internal detail"}';r=verify(f);self.assertIn('UNDECLARED_BODY_FIELDS',r['issues']);self.assertNotIn('stack_trace',json.dumps(r));self.assertNotIn('synthetic internal detail',json.dumps(r))
    def test_error_message_redacted(self):
        f=error_fixture();f['response']['body_utf8']='{"code":"NOT_FOUND","message":"synthetic private detail"}';r=verify(f);self.assertIn('ENUM_MISMATCH',r['issues']);self.assertNotIn('synthetic private detail',json.dumps(r))
    def test_error_free_text_schema_denied(self):
        f=error_fixture();f['contract']['statuses']['404']['body_schema']['properties']['message']={'type':'string','max_length':50}
        with self.assertRaises(ValueError):verify(f)
    def test_external_endpoint_rejected(self):
        f=fixture();f['contract']['url']='https://example.invalid/'
        with self.assertRaises(ValueError):verify(f)
    def test_immutability(self):
        f=fixture();old=copy.deepcopy(f);verify(f);self.assertEqual(old,f)
    def test_cli(self):
        r=subprocess.run([sys.executable,'-B',str(pathlib.Path(__file__).with_name('http_contract.py'))],input=json.dumps(fixture()).encode(),stdout=subprocess.PIPE,check=True);self.assertFalse(json.loads(r.stdout)['real_endpoint_verified'])
    def test_cli_invalid_redacted(self):
        r=subprocess.run([sys.executable,'-B',str(pathlib.Path(__file__).with_name('http_contract.py'))],input=b'{"response":"synthetic detail","response":"duplicate"}',stdout=subprocess.PIPE);self.assertEqual(r.returncode,2);self.assertNotIn('synthetic detail',r.stdout.decode())

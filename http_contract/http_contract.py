"""Offline HTTP-like response fixture contract; no URL, sockets or I/O endpoints."""
import json
import math
import re
import sys

MAX_BODY=65536
MAX_INPUT=262144
KEY=re.compile(r'[A-Za-z][A-Za-z0-9_]{0,63}\Z')
HEADER=re.compile(r'[A-Za-z][A-Za-z0-9-]{0,63}\Z')
MEDIA={'application/json','application/problem+json','none'}
SENSITIVE_HEADERS={'authorization','proxy-authorization','cookie','set-cookie','www-authenticate','x-api-key','x-auth-token'}
ERROR_KEYS={'code','message','retryable'}


def _pairs(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError('duplicate key')
        d[k]=v
    return d


def _decode(s):
    return json.loads(s,object_pairs_hook=_pairs,parse_constant=lambda _ :(_ for _ in ()).throw(ValueError('nonfinite JSON')))


def _int(v,lo,hi):
    if type(v) is not int or not lo<=v<=hi:raise ValueError('integer bound')
    return v


def _schema(s,depth=0,error=False):
    if depth>4 or type(s) is not dict or 'type' not in s:raise ValueError('schema depth/type')
    typ=s['type']
    if typ=='object':
        if set(s)!={'type','properties','required'} or type(s['properties']) is not dict or len(s['properties'])>32 or type(s['required']) is not list:raise ValueError('object schema')
        fields=s['properties'];required=s['required']
        if any(not isinstance(k,str) or not KEY.fullmatch(k) for k in fields) or any(not isinstance(k,str) or k not in fields for k in required) or len(set(required))!=len(required):raise ValueError('property identifiers')
        if error and (not set(fields)<=ERROR_KEYS or 'code' not in required or depth!=0):raise ValueError('error object must have approved fields and code')
        for k,v in fields.items():
            if error and (type(v) is not dict or v.get('type')!=('boolean' if k=='retryable' else 'enum')):raise ValueError('error fields must be fixed enums/boolean')
            _schema(v,depth+1)
    elif typ=='array':
        if set(s)!={'type','items','max_items'}:raise ValueError('array schema')
        _int(s['max_items'],0,128);_schema(s['items'],depth+1)
    elif typ=='string':
        if set(s)!={'type','max_length'}:raise ValueError('string schema')
        _int(s['max_length'],0,8192)
    elif typ=='integer':
        if set(s)!={'type','min','max'}:raise ValueError('integer schema')
        a=_int(s['min'],-10**12,10**12);b=_int(s['max'],-10**12,10**12)
        if a>b:raise ValueError('integer range')
    elif typ=='number':
        if set(s)!={'type'}:raise ValueError('number schema')
    elif typ in ('boolean','null'):
        if set(s)!={'type'}:raise ValueError('scalar schema')
    elif typ=='enum':
        if set(s)!={'type','values'} or type(s['values']) is not list or not 1<=len(s['values'])<=32 or any(type(x) is not str or len(x)>160 for x in s['values']) or len(set(s['values']))!=len(s['values']):raise ValueError('enum schema')
    else:raise ValueError('unsupported schema type')
    if depth==0 and error and typ!='object':raise ValueError('error response schema must be closed object')


def _match(s,v,depth=0):
    typ=s['type']
    if typ=='object':
        if type(v) is not dict:return 'BODY_TYPE_MISMATCH'
        if set(v)-set(s['properties']):return 'UNDECLARED_BODY_FIELDS'
        if set(s['required'])-set(v):return 'REQUIRED_BODY_FIELDS_MISSING'
        for k,x in v.items():
            e=_match(s['properties'][k],x,depth+1)
            if e:return e
    elif typ=='array':
        if type(v) is not list:return 'BODY_TYPE_MISMATCH'
        if len(v)>s['max_items']:return 'ARRAY_LIMIT'
        for x in v:
            e=_match(s['items'],x,depth+1)
            if e:return e
    elif typ=='string':
        if type(v) is not str:return 'BODY_TYPE_MISMATCH'
        if len(v)>s['max_length']:return 'STRING_LIMIT'
    elif typ=='integer':
        if type(v) is not int:return 'BODY_TYPE_MISMATCH'
        if not s['min']<=v<=s['max']:return 'INTEGER_RANGE'
    elif typ=='number':
        if type(v) not in (int,float) or not math.isfinite(v):return 'BODY_TYPE_MISMATCH'
    elif typ=='boolean' and type(v) is not bool:return 'BODY_TYPE_MISMATCH'
    elif typ=='null' and v is not None:return 'BODY_TYPE_MISMATCH'
    elif typ=='enum' and (type(v) is not str or v not in s['values']):return 'ENUM_MISMATCH'
    return None


def _result(issues):
    # Never emit raw response, field/header names, status details, exceptions or values.
    return {'schema':'http-contract-result-v1','status':'HOLD' if issues else 'FIXTURE_CONSISTENT_UNVERIFIED','issues':list(dict.fromkeys(issues)),'response_contents_logged':False,'credentials_used':False,'network_called':False,'real_endpoint_verified':False,'production_ready':False}


def verify(data):
    if type(data) is not dict or set(data)!={'schema','contract','response'} or data['schema']!='http-contract-fixture-v1':raise ValueError('profile')
    c=data['contract'];r=data['response']
    if type(c) is not dict or set(c)!={'method','statuses'} or c['method'] not in ('GET','POST','PUT','PATCH','DELETE','HEAD') or type(c['statuses']) is not dict or not 1<=len(c['statuses'])<=12:raise ValueError('contract')
    for k,v in c['statuses'].items():
        if not isinstance(k,str) or not re.fullmatch(r'[245][0-9]{2}',k) or type(v) is not dict or set(v)!={'media_type','body_schema'} or v['media_type'] not in MEDIA:raise ValueError('status contract')
        n=int(k);empty=n in (204,205) or c['method']=='HEAD'
        if empty!=(v['media_type']=='none') or empty!=(v['body_schema'] is None):raise ValueError('empty-body contract')
        if not empty:_schema(v['body_schema'],error=n>=400)
    if type(r) is not dict or set(r)!={'status','headers','body_utf8'}:raise ValueError('response profile')
    n=_int(r['status'],100,599); h=r['headers'];body=r['body_utf8']
    if type(h) is not list or len(h)>32 or type(body) is not str:raise ValueError('response bounds')
    issues=[]; headers={}
    for pair in h:
        if type(pair) is not list or len(pair)!=2 or not isinstance(pair[0],str) or not HEADER.fullmatch(pair[0]) or not isinstance(pair[1],str) or len(pair[1])>1024 or any(ord(ch)<32 or ord(ch)==127 for ch in pair[1]):return _result(['MALFORMED_HEADER'])
        key=pair[0].lower()
        if key in headers:issues.append('DUPLICATE_HEADER')
        if key in SENSITIVE_HEADERS:issues.append('SENSITIVE_HEADER_UNSUPPORTED')
        headers[key]=pair[1]
    spec=c['statuses'].get(str(n))
    if spec is None:return _result(issues+['UNEXPECTED_STATUS'])
    raw=body.encode('utf8')
    if len(raw)>MAX_BODY:return _result(issues+['BODY_SIZE_LIMIT'])
    ctype=headers.get('content-type')
    if 'content-encoding' in headers and headers['content-encoding'].strip().lower()!='identity':issues.append('ENCODING_UNSUPPORTED')
    if 'transfer-encoding' in headers:issues.append('TRANSFER_ENCODING_UNSUPPORTED')
    if 'content-length' in headers:
        length=headers['content-length']
        if not re.fullmatch(r'[0-9]{1,7}',length) or (c['method']!='HEAD' and int(length)!=len(raw)):issues.append('CONTENT_LENGTH_MISMATCH')
    if spec['media_type']=='none':
        if raw:issues.append('BODY_FORBIDDEN')
        if n in (204,205) and ctype is not None:issues.append('EMPTY_RESPONSE_CONTENT_TYPE_REVIEW')
        return _result(issues)
    if ctype is None:issues.append('CONTENT_TYPE_MISSING')
    else:
        parts=[p.strip().lower() for p in ctype.split(';')]
        if parts[0]!=spec['media_type'] or len(parts)>2 or (len(parts)==2 and parts[1] not in ('charset=utf-8','charset="utf-8"')):issues.append('CONTENT_TYPE_MISMATCH')
    try:value=_decode(body);err=_match(spec['body_schema'],value)
    except (ValueError,TypeError,RecursionError,OverflowError):err='BODY_JSON_INVALID'
    if err:issues.append(err)
    return _result(issues)


def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT+1)
        if len(raw)>MAX_INPUT:raise ValueError('bound')
        result=verify(_decode(raw.decode('utf8')));print(json.dumps(result,indent=2));return 0 if not result['issues'] else 1
    except (ValueError,TypeError,UnicodeError,RecursionError,OverflowError):
        print(json.dumps(_result(['INVALID_FIXTURE_PROFILE'])));return 2

if __name__=='__main__':raise SystemExit(main())

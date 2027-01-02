"""Read-only offline capability discovery/ranking. Data only; no network/install/exec.
Python standard library. Not a license/security validator or approval authority.
"""
import argparse, collections, datetime as dt, hashlib, json, re, sys, unicodedata
from pathlib import Path
from urllib.parse import urlsplit

MAX_BYTES=4*1024*1024
MAX_RECORDS=1200
MAX_QUERIES=24
IDENT=re.compile(r'^[a-z0-9][a-z0-9_.:/#-]{0,159}$')
GH_PART=re.compile(r'^[a-z0-9_.-]{1,100}$')
SPDX_OK={'MIT','Apache-2.0','BSD-2-Clause','BSD-3-Clause','ISC','CC0-1.0','Unlicense','OFL-1.1','Zlib','MPL-2.0','GPL-2.0-only','GPL-2.0-or-later','GPL-3.0-only','GPL-3.0-or-later','LGPL-2.1-only','LGPL-2.1-or-later','LGPL-3.0-only','LGPL-3.0-or-later'}
COPYLEFT={'MPL-2.0','GPL-2.0-only','GPL-2.0-or-later','GPL-3.0-only','GPL-3.0-or-later','LGPL-2.1-only','LGPL-2.1-or-later','LGPL-3.0-only','LGPL-3.0-or-later'}
EVIDENCE={'APPROVED':5,'TESTED':4,'TESTED_NARROW':3,'SOURCE_VERIFIED':2,'DOCUMENTED':1,'UNKNOWN':0}
STATUS={'APPROVED','TESTED','SECURITY_REVIEWED','EXPERIMENTAL','UNDER_REVIEW','DISCOVERED','REJECTED','DEPRECATED','QUARANTINED','UNKNOWN'}
STATUS_PREF={'APPROVED':4,'TESTED':3,'SECURITY_REVIEWED':2,'EXPERIMENTAL':1,'DISCOVERED':0,'UNDER_REVIEW':0}
RECORD_FIELDS={'id','name','kind','repo','unit','source','source_url','last_verified','license','commercial_rights','output_rights','permissions','security','cost','status','evidence','receipt_id','functions','domains','stars'}
REQUEST_FIELDS={'as_of','queries','known_used_ids','blocked_ids','project_banned_ids','limit_per_query','stale_after_days'}

def fail(s):raise ValueError(s)
def strict(d,keys,name):
    if type(d) is not dict or set(d)!=keys:fail(name+' exact fields required')
    return d
def text(x,n=600,allow_empty=False):
    if type(x) is not str or len(x)>n or (not x and not allow_empty) or any(ord(c)<32 for c in x):fail('invalid text field')
    return x
def ident(x):
    x=text(x,160).lower()
    if not IDENT.fullmatch(x):fail('invalid identifier')
    return x
def items(x,cap=32):
    if type(x) is not list or len(x)>cap:fail('invalid list')
    return x
def terms(x,cap=32):
    return [text(v,200) for v in items(x,cap)]
def enum(x,allowed,name):
    if type(x) is not str or x not in allowed:fail('invalid '+name)
    return x
def intbound(x,l,h):
    if type(x) is not int or not l<=x<=h:fail('integer bounds')
    return x
def date(x):
    if type(x) is not str or not re.fullmatch(r'\d{4}-\d{2}-\d{2}',x):fail('date ISO required')
    return dt.date.fromisoformat(x)

def read_json(path):
    with Path(path).open('rb') as f:data=f.read(MAX_BYTES+1)
    if len(data)>MAX_BYTES:fail('input byte cap')
    def pairs(seq):
        out={}
        for k,v in seq:
            if k in out:fail('duplicate JSON key')
            out[k]=v
        return out
    def constant(_):fail('nonfinite JSON number')
    return json.loads(data,object_pairs_hook=pairs,parse_constant=constant),hashlib.sha256(data).hexdigest()

def url(value):
    if type(value) is not str or len(value)>500 or re.search(r'[\s\x00-\x1f\\]',value):return None
    try:
        u=urlsplit(value)
        if u.scheme!='https' or not u.hostname or u.username or u.password or u.port not in (None,443):return None
        return value
    except ValueError:return None
def github_repo(value):
    if not url(value):return None
    u=urlsplit(value)
    if u.hostname!='github.com':return None
    parts=u.path.strip('/').lower().split('/')
    if len(parts)<2:return None
    owner,repo=parts[:2];repo=repo.removesuffix('.git')
    if not GH_PART.fullmatch(owner) or not GH_PART.fullmatch(repo) or owner in {'.','..'} or repo in {'.','..'}:return None
    return owner+'/'+repo

def normalize_license(raw):
    if not isinstance(raw,str):return 'UNKNOWN'
    if re.search(r'\bAGPL\b|non[- ]commercial|CC-BY-NC|\bNC[- ]',raw,re.I):return 'RESTRICTED_NC_AGPL'
    if raw in SPDX_OK:return raw
    # Only short, unambiguous labels. Never infer grant from long/mixed layer prose.
    m=re.fullmatch(r'(MIT|Apache-2.0|BSD-2-Clause|BSD-3-Clause|ISC|GPL-3.0|GPL-2.0) \((?:ours|documented|LICENSE(?: file)? verified(?: in clone)?(?: \d{4}-\d{2}-\d{2})?)\)',raw)
    if m:return {'GPL-3.0':'GPL-3.0-only','GPL-2.0':'GPL-2.0-only'}.get(m[1],m[1])
    if raw in {'GPL-3.0','GPL-2.0'}:return raw+'-only'
    return 'UNKNOWN'

def declared_rights(s):
    t=s.lower()
    if re.search(r'non[- ]commercial|\bdenied\b|not permitted|not allowed|\bprohibited\b',t):return 'denied'
    if re.search(r'unknown|verify|separate|see license|review|provider terms|per license_layers|check rights',t):return 'unknown'
    if re.search(r'\ballowed\b|\bpermitted\b|allows commercial use',t):return 'allowed'
    return 'unknown'
def output_rights(s):
    t=s.lower()
    if re.search(r'non[- ]commercial|\bdenied\b|not permitted|not allowed|\bprohibited\b',t):return 'denied'
    if re.search(r'unknown|verify|separate|see license|review|provider terms|per license|check rights',t):return 'unknown'
    if t=='yours' or t.startswith('yours (') or t=='cc0':return 'allowed'
    return 'unknown'
def permission(s):
    t=s.lower()
    if 'rejected' in t or 'not installed' in t:return 'denied'
    if re.search(r'unknown|\bhigh\b|medium|verify|review|audit before|see limitations|least privilege',t):return 'unknown'
    if t in {'none','low: local files only','read trusted inputs and write new local output','low local image files only, no network','low: local csv files only'}:return 'declared_low'
    return 'unknown'
def security(s):
    t=s.upper()
    if 'QUARANTINED' in t or 'REJECTED' in t:return 'rejected'
    if t=='REVIEWED' or t.startswith('SECURITY_REVIEWED ('):return 'reviewed'
    return 'unknown'

def kind_for(typ):
    t=typ.lower()
    if 'skill' in t:return 'skill'
    if 'mcp' in t:return 'mcp'
    if 'plugin' in t:return 'plugin'
    if 'model' in t:return 'model'
    if 'dataset' in t or 'asset' in t:return 'data'
    return 'tool'
def canonical(kind,repo,unit,fallback):
    return kind+':'+repo+('#'+unit if unit else '') if repo else 'record:'+fallback

def adapt_catalog(data,digest):
    if type(data) is not dict or type(data.get('capabilities')) is not list:fail('cap-hub catalog shape')
    rows=items(data['capabilities'],MAX_RECORDS);out=[]
    for x in rows:
        if type(x) is not dict:fail('catalog row')
        i=ident(x['id']);name=text(x['name'],100);kind=kind_for(text(x['type'],50));repo=github_repo(x['source_repository'])
        # A repo can contain separate skills/other components; do not conflate.
        unit=i if kind=='skill' and repo else ''
        status=x.get('current_status')
        status=status if type(status) is str and status in STATUS else 'UNKNOWN'
        ev=x.get('evidence_level')
        ev={'VERIFIED':'SOURCE_VERIFIED','TESTED_LOCAL':'TESTED','UNVERIFIED':'UNKNOWN'}.get(ev,ev)
        ev=ev if type(ev) is str and ev in EVIDENCE else 'UNKNOWN'
        if status=='APPROVED' and ev in {'TESTED','TESTED_NARROW'}:ev='APPROVED'
        cost={'FREE_OPEN_SOURCE_LOCAL':'free_oss','FREE_OPEN_SOURCE_HOSTED':'free_oss','PAID':'paid','FREE_PROPRIETARY':'proprietary'}.get(x.get('cost_classification'),'unknown')
        license=normalize_license(x.get('license'))
        domains=terms(x.get('domains',[]),32)
        # Deliberately ignore installation/usage/rollback examples, fallback commands,
        # scores, local paths, arbitrary test-result descriptions and instruction text.
        funcs=[text(x['name'],100),text(x['category'],100),text(x['description'],600)]
        repo_url=url(x['source_repository']);source_url=url(x['official_url']) or repo_url
        ver=date(x['last_verified']).isoformat()
        stars=None  # legacy usage_stats may conflate stars with confidence or installs
        out.append(dict(id=i,name=name,kind=kind,canonical=canonical(kind,repo,unit,i),repo=repo,unit=unit,source='library',source_url=source_url,last_verified=ver,license=license,commercial_rights=declared_rights(x['commercial_rights']),output_rights=output_rights(x['output_rights']),permissions=permission(x['required_permissions']),security=security(x['security_status']),cost=cost,status=status,evidence=ev,receipt_id='catalog-sha256:'+digest+':'+i,functions=funcs,domains=domains,stars=stars))
    return out

def adapt_records(data,role):
    strict(data,{'records'},role)
    out=[]
    for q in items(data['records'],MAX_RECORDS):
        strict(q,RECORD_FIELDS,'record')
        i=ident(q['id']);kind=enum(q['kind'],{'tool','skill','plugin','mcp','model','data'},'kind')
        source=enum(q['source'],{'registry'} if role=='registry' else {'github','skills_sh'},'source')
        repo=github_repo(q['repo']) if q['repo'] is not None else None
        if q['repo'] is not None:
            if repo is None:fail('repo must be exact GitHub URL')
            ru=urlsplit(q['repo'])
            if len(ru.path.strip('/').split('/'))!=2 or ru.query or ru.fragment:fail('repo URL must not include subpath/query/fragment')
        unit=ident(q['unit']) if q['unit'] else ''
        if kind=='skill' and repo and not unit:fail('skill repo requires distinct unit')
        source_url=url(q['source_url']) if q['source_url'] is not None else None
        if q['source_url'] is not None and not source_url:fail('invalid source URL')
        if source=='github' and (not repo or github_repo(source_url)!=repo):fail('GitHub receipt source/repo mismatch')
        if source=='skills_sh':
            if not repo or not unit or kind!='skill' or not source_url:fail('skills.sh exact skill source required')
            u=urlsplit(source_url)
            if u.hostname!='skills.sh' or u.path.strip('/').lower()!=repo+'/'+unit:fail('skills.sh identity mismatch')
        level=enum(q['evidence'],set(EVIDENCE),'evidence')
        # Search metadata can never certify real execution or owner approval.
        if source!='registry' and EVIDENCE[level]>EVIDENCE['SOURCE_VERIFIED']:level='SOURCE_VERIFIED'
        st=enum(q['status'],STATUS,'status')
        if source!='registry' and st in {'APPROVED','TESTED','SECURITY_REVIEWED'}:st='DISCOVERED'
        star=q['stars']
        if star is not None:intbound(star,0,10_000_000)
        out.append(dict(id=i,name=text(q['name'],100),kind=kind,canonical=canonical(kind,repo,unit,i),repo=repo,unit=unit,source=source,source_url=source_url,last_verified=date(q['last_verified']).isoformat(),license=normalize_license(text(q['license'],200)),commercial_rights=enum(q['commercial_rights'],{'allowed','unknown','denied'},'commercial rights'),output_rights=enum(q['output_rights'],{'allowed','unknown','denied'},'output rights'),permissions=enum(q['permissions'],{'reviewed_low','declared_low','unknown','denied'},'permissions'),security=enum(q['security'],{'reviewed','unknown','rejected'},'security'),cost=enum(q['cost'],{'free_oss','paid','proprietary','unknown'},'cost'),status=st,evidence=level,receipt_id=ident(q['receipt_id']),functions=terms(q['functions']),domains=terms(q['domains']),stars=star))
    return out

def tokens(x):
    return re.findall(r'\w+',unicodedata.normalize('NFKC',x).casefold(),re.UNICODE)
def phrase_hit(q,values):
    seq=tokens(q)
    if not seq:return False
    for v in values:
        a=tokens(v)
        if any(a[i:i+len(seq)]==seq for i in range(len(a)-len(seq)+1)):return True
    return False

def unique_terms(values):
    seen=set();out=[]
    for x in values:
        key=tuple(tokens(x))
        if key not in seen:seen.add(key);out.append(x)
    return out

def rank(records,request):
    strict(request,REQUEST_FIELDS,'request')
    today=date(request['as_of'])
    limit=intbound(request['limit_per_query'],1,100);stale_days=intbound(request['stale_after_days'],1,365)
    used={ident(i) for i in items(request['known_used_ids'],MAX_RECORDS)}
    blocked={ident(i) for i in items(request['blocked_ids'],MAX_RECORDS)}
    banned={ident(i) for i in items(request['project_banned_ids'],MAX_RECORDS)}
    queries=items(request['queries'],MAX_QUERIES)
    if not queries:fail('no queries')
    groups=collections.defaultdict(list);by_id=collections.defaultdict(set)
    for q in records:
        groups[q['canonical']].append(q);by_id[q['id']].add(q['canonical'])
    prepared=[]
    for key,rows in sorted(groups.items()):
        ids=sorted({r['id'] for r in rows});idset=set(ids);reasons=set()
        if idset&blocked:reasons.add('BLOCKED_ID')
        if idset&banned:reasons.add('PROJECT_EXCLUSION')
        if any(len(by_id[i])>1 for i in ids):reasons.add('IDENTITY_CONFLICT')
        licenses={q['license'] for q in rows}
        if len(licenses)>1:reasons.add('LICENSE_CONFLICT')
        for r in rows:
            if r['license']=='RESTRICTED_NC_AGPL':reasons.add('NC_OR_AGPL')
            elif r['license'] not in SPDX_OK:reasons.add('LICENSE_UNKNOWN_OR_UNRECOGNIZED')
            if r['cost']!='free_oss':reasons.add('NONFREE_PROPRIETARY_OR_COST_UNKNOWN')
            if r['commercial_rights']!='allowed':reasons.add('COMMERCIAL_RIGHTS_'+r['commercial_rights'].upper())
            if r['output_rights']!='allowed':reasons.add('OUTPUT_RIGHTS_'+r['output_rights'].upper())
            if r['permissions'] not in {'reviewed_low','declared_low'}:reasons.add('PERMISSIONS_'+r['permissions'].upper())
            if r['security']!='reviewed':reasons.add('SECURITY_'+r['security'].upper())
            if r['status'] in {'REJECTED','DEPRECATED','QUARANTINED','UNKNOWN'}:reasons.add('STATUS_'+r['status'])
            age=(today-date(r['last_verified'])).days
            if age<0:reasons.add('FUTURE_VERIFICATION_DATE')
            if age>stale_days:reasons.add('STALE_VERIFICATION')
        best=min(rows,key=lambda r:(-EVIDENCE[r['evidence']],-STATUS_PREF.get(r['status'],-1),-date(r['last_verified']).toordinal(),r['id'],r['receipt_id']))
        evidence=[{k:r[k] for k in ('id','source','source_url','last_verified','license','status','evidence','receipt_id')} for r in sorted(rows,key=lambda r:(r['source'],r['id'],r['receipt_id']))]
        prepared.append({'key':key,'ids':ids,'best':best,'reasons':sorted(reasons),'already_used':bool(idset&used),'evidence':evidence,'functions':[v for r in rows for v in r['functions']],'domains':[v for r in rows for v in r['domains']],'stars':max((r['stars'] for r in rows if r['stars'] is not None),default=None)})
    result=[];seen=set()
    for query in queries:
        strict(query,{'id','functions','domains'},'query');qid=ident(query['id'])
        if qid in seen:fail('duplicate query id')
        seen.add(qid);f=unique_terms(terms(query['functions'],16));d=unique_terms(terms(query['domains'],16))
        if not f and not d:fail('empty functional query')
        if any(not tokens(x) for x in f+d):fail('query must contain terms')
        candidates=[];quarantine=[];already=[];counts=collections.Counter()
        for g in prepared:
            fm=[v for v in f if phrase_hit(v,g['functions'])]
            dm=[v for v in d if phrase_hit(v,g['domains'])]
            if (f and not fm) or (d and not dm):continue
            best=g['best']
            why=['MATCHED_FUNCTION:'+v for v in fm]+['MATCHED_DOMAIN:'+v for v in dm]+['DECLARED_EVIDENCE:'+best['evidence'],'DECLARED_STATUS:'+best['status']]
            if best['license'] in COPYLEFT:why.append('COPYLEFT_OBLIGATIONS_REVIEW_REQUIRED')
            elif best['license'] in SPDX_OK:why.append('RECOGNIZED_LICENSE_LABEL_NOT_LEGAL_VERIFICATION')
            why+=g['reasons']
            row={'canonical':g['key'],'ids':g['ids'],'name':best['name'],'source_evidence':g['evidence'],'evidence_level':best['evidence'],'status':best['status'],'license':best['license'],'last_verified':best['last_verified'],'matched_functions':fm,'matched_domains':dm,'stars_tiebreak_only':g['stars'],'already_used':g['already_used'],'reasons':why,'next_step':'Manual source/license/security verification, scoped offline functional test, separate human or authorized promotion review.','auto_approval':False,'allow_install':False,'allow_execution':False}
            if g['reasons']:
                row['disposition']='QUARANTINE_REVIEW_ONLY';quarantine.append(row);counts['quarantined']+=1
            elif g['already_used']:
                row['disposition']='ALREADY_USED_REVIEW_ONLY';already.append(row);counts['already_used']+=1
            else:
                row['disposition']='CANDIDATE_TEST_REQUIRED';candidates.append(row);counts['candidates']+=1
        # Stars only after declared evidence/status, relevance and recency; never called quality.
        sort=lambda x:(-EVIDENCE[x['evidence_level']],-STATUS_PREF.get(x['status'],-1),-len(x['matched_functions']),-len(x['matched_domains']),-date(x['last_verified']).toordinal(),-(x['stars_tiebreak_only'] if x['stars_tiebreak_only'] is not None else -1),x['canonical'])
        result.append({'query_id':qid,'counts':dict(counts),'candidates':sorted(candidates,key=sort)[:limit],'quarantine':sorted(quarantine,key=sort)[:limit],'already_used':sorted(already,key=sort)[:limit],'truncated_at':limit})
    return {'status':'DISCOVERY_ONLY_NO_PROMOTION','as_of':today.isoformat(),'input_records':len(records),'unique_groups':len(groups),'collapsed_rows':len(records)-len(groups),'queries':result,'policy':'Metadata claims only. Unknown/conflicting rights, permission, security, cost, stale dates and rejected/deprecated/blocked entries quarantine. No network/install/execution/approval.', 'auto_approval':False}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--catalog');p.add_argument('--registry');p.add_argument('--receipts');p.add_argument('--request',required=True)
    args=p.parse_args();records=[];sources={}
    for role in ('catalog','registry','receipts'):
        path=getattr(args,role)
        if path:
            data,digest=read_json(path);sources[role+'_sha256']=digest
            records+=adapt_catalog(data,digest) if role=='catalog' else adapt_records(data,role)
    if not records or len(records)>MAX_RECORDS:fail('combined record bound')
    request,digest=read_json(args.request);sources['request_sha256']=digest
    out=rank(records,request);out['input_source_pins']=sources
    print(json.dumps(out,indent=2,ensure_ascii=False,allow_nan=False))
if __name__=='__main__':
    try:main()
    except (ValueError,KeyError,TypeError,RecursionError,OSError) as e:
        print('input rejected: '+type(e).__name__,file=sys.stderr);raise SystemExit(2)

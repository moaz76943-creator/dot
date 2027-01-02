"""Bounded data-only dependency inventory delta and advisory, not a scanner."""
import json
import re
import sys

MAX_ROWS=4096
ECOSYSTEMS={'pub','npm','pypi','maven','swift','cargo','generic'}
LICENSES={'MIT','Apache-2.0','BSD-2-Clause','BSD-3-Clause','ISC','MPL-2.0','LGPL-2.1-only','LGPL-2.1-or-later','LGPL-3.0-only','LGPL-3.0-or-later','GPL-2.0-only','GPL-2.0-or-later','GPL-3.0-only','GPL-3.0-or-later','AGPL-3.0-only','AGPL-3.0-or-later','CC0-1.0','CC-BY-4.0','OFL-1.1','Unlicense','Zlib','BSL-1.0','0BSD'}
EVIDENCE={'unknown','declared','verified_reported'}
CACHE={'available_reported','missing_reported','unknown','not_required'}
TOKEN=re.compile(r'[A-Za-z0-9][A-Za-z0-9._+~-]{0,119}\Z')
SUPPLIER=re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]{0,119}\Z')


def _enum(v,values):
    if not isinstance(v,str) or v not in values:raise ValueError('invalid enum')
    return v


def _name(eco,name):
    if not isinstance(name,str) or len(name)>180:raise ValueError('dependency name')
    if eco=='npm':
        if not re.fullmatch(r'(?:@[a-z0-9][a-z0-9._-]*/)?[a-z0-9][a-z0-9._-]*',name):raise ValueError('npm name')
    elif eco=='maven':
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]*:[A-Za-z0-9][A-Za-z0-9._-]*',name):raise ValueError('maven coordinate')
    elif eco=='pypi':
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]*',name):raise ValueError('PyPI name')
        name=re.sub(r'[-_.]+','-',name).lower()
    elif eco=='pub':
        if not re.fullmatch(r'[a-z][a-z0-9_]*',name):raise ValueError('pub name')
    elif not TOKEN.fullmatch(name):raise ValueError('name')
    return name


def _version(v):
    # Opaque exact locked label; not a semver resolver and no range/URL.
    if not isinstance(v,str) or not TOKEN.fullmatch(v) or v.lower() in {'latest','stable','current','head','main','master','develop','unknown'}:raise ValueError('exact version required')
    return v


def _row(raw):
    fields={'ecosystem','name','supplier','version','relation','license','license_evidence','source_sha256','source_evidence','source_scope','offline'}
    if type(raw) is not dict or set(raw)!=fields:raise ValueError('dependency fields')
    eco=_enum(raw['ecosystem'],ECOSYSTEMS);name=_name(eco,raw['name']);supplier=raw['supplier']
    if supplier is not None and (not isinstance(supplier,str) or not SUPPLIER.fullmatch(supplier)):raise ValueError('supplier label')
    version=_version(raw['version']); relation=_enum(raw['relation'],{'direct','transitive'});license=raw['license']
    if license is not None and (not isinstance(license,str) or not 1<=len(license)<=120 or not re.fullmatch(r'[A-Za-z0-9 .()+-]+',license)):raise ValueError('license declaration')
    lic_ev=_enum(raw['license_evidence'],EVIDENCE); source_ev=_enum(raw['source_evidence'],EVIDENCE); scope=_enum(raw['source_scope'],{'source_archive','package_artifact','lockfile_only','unknown'})
    digest=raw['source_sha256']
    if digest is not None and (not isinstance(digest,str) or not re.fullmatch(r'[a-f0-9]{64}',digest)):raise ValueError('source digest')
    offline=_enum(raw['offline'],CACHE)
    return f'{eco}:{name}', {'supplier':supplier,'version':version,'relation':relation,'license':license,'license_evidence':lic_ev,'source_sha256':digest,'source_evidence':source_ev,'source_scope':scope,'offline':offline}


def _inventory(rows):
    if type(rows) is not list or len(rows)>MAX_ROWS:raise ValueError('inventory rows')
    result={}; duplicates=set()
    for raw in rows:
        ident,row=_row(raw)
        if ident in result:duplicates.add(ident)
        else:result[ident]=row
    return result,sorted(duplicates)


def audit(data):
    fields={'schema','allowed_licenses','require_offline','prior','new'}
    if type(data) is not dict or set(data)!=fields or data['schema']!='dependency-audit-v1':raise ValueError('schema')
    values=data['allowed_licenses']
    if type(values) is not list or len(values)>len(LICENSES):raise ValueError('license policy')
    allowed=[_enum(v,LICENSES) for v in values]
    if len(set(allowed))!=len(allowed):raise ValueError('duplicate license policy')
    if type(data['require_offline']) is not bool:raise ValueError('offline policy')
    prior,pdups=_inventory(data['prior']);new,ndups=_inventory(data['new'])
    common=set(prior)&set(new); added=sorted(set(new)-set(prior));removed=sorted(set(prior)-set(new));changes=[]
    for id in sorted(common):
        a,b=prior[id],new[id];fields_changed=sorted(k for k in a if a[k]!=b[k])
        if fields_changed:changes.append({'id':id,'changed_fields':fields_changed,'prior_version':a['version'],'new_version':b['version'],'prior_license':a['license'],'new_license':b['license']})
    issues=[]
    for label,dups in (('prior',pdups),('new',ndups)):
        for id in dups:issues.append({'id':id,'reason':f'{label} duplicate/ambiguous identity; cannot disambiguate versions or suppliers'})
    for id,row in sorted(prior.items()):
        if row['license'] not in LICENSES or row['license_evidence']!='verified_reported':issues.append({'id':id,'reason':'prior license identity/evidence unresolved; historical comparison uncertain'})
    for id,row in sorted(new.items()):
        if row['supplier'] is None:issues.append({'id':id,'reason':'supplier unknown'})
        lic=row['license']
        if lic not in LICENSES:issues.append({'id':id,'reason':'missing/unknown/compound license; independent review required'})
        elif lic not in allowed:issues.append({'id':id,'reason':'license outside declared project policy'})
        if row['license_evidence']!='verified_reported':issues.append({'id':id,'reason':'license source evidence absent or merely declared'})
        if row['source_sha256'] is None or row['source_evidence']!='verified_reported' or row['source_scope'] not in {'source_archive','package_artifact'}:issues.append({'id':id,'reason':'artifact/source digest verification report missing; lockfile hash not artifact proof'})
        if data['require_offline'] and row['offline']!='available_reported':issues.append({'id':id,'reason':'offline availability not reported confirmed'})
        if id in common:
            prev=prior[id]
            if row['version']!=prev['version'] and row['source_sha256'] is not None and row['source_sha256']==prev['source_sha256']:issues.append({'id':id,'reason':'changed version with same source/artifact digest; review provenance'})
            if row['supplier']!=prev['supplier']:issues.append({'id':id,'reason':'supplier changed; independently review source identity'})
            if row['version']==prev['version'] and row['source_sha256']!=prev['source_sha256']:issues.append({'id':id,'reason':'same version changed artifact identity; independently review'})
    return {'schema':'dependency-audit-result-v1','status':'HOLD' if issues or added or removed or changes else 'INVENTORY_CONSISTENT_UNVERIFIED','added':added,'removed':removed,'changes':changes,'prior_count':len(prior),'new_count':len(new),'issues':issues,'changes_require_review':bool(added or removed or changes),'independent_source_verified':False,'independent_license_verified':False,'offline_restore_verified':False,'vulnerability_scan_performed':False,'production_ready':False,'executed':False}


def _pairs(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError('duplicate JSON key')
        d[k]=v
    return d


def main():
    try:
        raw=sys.stdin.buffer.read(4_000_001)
        if len(raw)>4_000_000:raise ValueError('input size')
        report=audit(json.loads(raw.decode('utf8'),object_pairs_hook=_pairs));print(json.dumps(report,indent=2));return 0
    except (ValueError,TypeError,UnicodeError,RecursionError):
        print(json.dumps({'status':'HOLD_INVALID_PROFILE','production_ready':False,'executed':False}));return 2

if __name__=='__main__':raise SystemExit(main())

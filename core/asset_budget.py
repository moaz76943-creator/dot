"""Data-only asset manifest budget and offline/online completeness advisor."""
import json
import re
import sys
from pathlib import PurePosixPath
from advisor import _no_duplicates


def _int(v,low,high):
    if type(v) is not int or not low<=v<=high:raise ValueError('integer range')
    return v


def _path(v):
    if not isinstance(v,str) or len(v)>200 or not re.fullmatch(r'[A-Za-z0-9._/-]+',v):raise ValueError('asset identifier')
    p=PurePosixPath(v)
    if p.is_absolute() or str(p)!=v or any(x in {'.','..'} or x.startswith('.') for x in p.parts) or not p.parts:raise ValueError('noncanonical asset identifier')
    return v


def _allowlist(v):
    if not isinstance(v,list) or len(v)>4096:raise ValueError('allowlist')
    paths=[_path(x) for x in v]
    if len(set(x.casefold() for x in paths))!=len(paths):raise ValueError('duplicate/case-colliding path')
    return set(paths)


def advise_assets(data):
    fields={'schema','budget_bundled_bytes','allowed_assets','required_offline','required_online','assets'}
    if type(data) is not dict or set(data)!=fields or data['schema']!='asset-budget-v1':raise ValueError('schema')
    cap=_int(data['budget_bundled_bytes'],0,2**40)
    allowed=_allowlist(data['allowed_assets']); offline=_allowlist(data['required_offline']); online=_allowlist(data['required_online'])
    if not offline|online<=allowed or offline&online:raise ValueError('required paths must be distinct subsets of allowlist')
    if not isinstance(data['assets'],list) or len(data['assets'])>4096:raise ValueError('asset rows')
    assets={}; folds=set()
    for a in data['assets']:
        if type(a) is not dict or set(a)!={'path','bytes','sha256','placement'}:raise ValueError('asset fields')
        p=_path(a['path']); h=a['sha256']; placement=a['placement']; n=_int(a['bytes'],0,2**40)
        if p.casefold() in folds:raise ValueError('duplicate asset path')
        if not isinstance(h,str) or not re.fullmatch(r'[0-9a-f]{64}',h):raise ValueError('digest')
        if placement not in ('bundled','remote'):raise ValueError('placement')
        folds.add(p.casefold()); assets[p]=(n,placement)
    bundled=sum(n for n,place in assets.values() if place=='bundled')
    remote=sum(n for n,place in assets.values() if place=='remote')
    unlisted=sorted(set(assets)-allowed)
    missing=sorted((offline|online)-set(assets))
    required_remote_only=sorted(p for p in offline&set(assets) if assets[p][1]!='bundled')
    reasons=[]
    if bundled>cap:reasons.append('declared bundled bytes exceed per-project budget')
    if unlisted:reasons.append('unexpected asset identifiers')
    if missing:reasons.append('required assets absent from manifest')
    if required_remote_only:reasons.append('required offline assets are remote-only')
    return {'schema':'asset-budget-advice-v1','status':'HOLD_MANIFEST_CONFLICT' if reasons else 'PLAN_CONSISTENT_UNVERIFIED','reasons':reasons,'budget_bundled_bytes':cap,'declared_bundled_bytes':bundled,'declared_remote_bytes':remote,'unexpected_assets':unlisted,'missing_required_assets':missing,'offline_required_remote_only':required_remote_only,'manifest_hashes_verified':False,'actual_package_size_verified':False,'remote_availability_verified':False,'offline_behavior_verified':False,'production_ready':False,'executed':False}


def main():
    try:
        raw=sys.stdin.buffer.read(2_000_001)
        if len(raw)>2_000_000:raise ValueError('size')
        data=json.loads(raw.decode('utf8'),object_pairs_hook=_no_duplicates)
        print(json.dumps(advise_assets(data),indent=2));return 0
    except (TypeError,ValueError,UnicodeError,RecursionError):
        print(json.dumps({'status':'HOLD_INVALID_PROFILE','production_ready':False,'executed':False}));return 2

if __name__=='__main__':raise SystemExit(main())

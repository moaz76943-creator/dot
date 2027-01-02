"""Data-only bounded localization inventory audit; no message execution/translation."""
import json
import re
import sys

LOCALE=re.compile(r'[a-z]{2,3}(?:-[A-Z][a-z]{3})?(?:-(?:[A-Z]{2}|[0-9]{3}))?\Z')
KEY=re.compile(r'[A-Za-z_][A-Za-z0-9_.-]{0,119}\Z')
NAME=re.compile(r'[A-Za-z_][A-Za-z0-9_]{0,79}\Z')
RTL_LANGS={'ar','fa','he','ur','ps','sd','ug','yi','dv','ckb','ks'}
RTL_SCRIPTS={'Arab','Hebr','Thaa','Nkoo','Adlm','Rohg','Syrc'}
TYPES={'String','int','double','num','DateTime','Object','bool'}
FORMAT_TYPES={'number':{'int','double','num'},'date':{'DateTime'},'time':{'DateTime'}}


def _locale(v):
    if not isinstance(v,str) or not LOCALE.fullmatch(v):raise ValueError('locale')
    return v


def _key(v):
    if not isinstance(v,str) or not KEY.fullmatch(v):raise ValueError('message key')
    return v


def placeholders(message):
    """Subset of ICU argument grammar; syntax and complex format support explicit."""
    if not isinstance(message,str) or len(message)>8192:raise ValueError('message type/size')
    i=0; args={}; quoted=False
    while i<len(message):
        c=message[i]
        if c=="'":
            if i+1<len(message) and message[i+1]=="'":i+=2;continue
            if quoted:quoted=False
            elif i+1<len(message) and message[i+1] in '{}':quoted=True
            i+=1;continue
        if quoted:i+=1;continue
        if c=='}':return None,'unbalanced closing brace'
        if c!='{':i+=1;continue
        end=message.find('}',i+1)
        if end<0:return None,'unclosed argument'
        body=message[i+1:end]
        fields=[x.strip() for x in body.split(',')]
        if len(fields)>2 or '{' in body or len(fields)==2 and fields[1] in {'plural','select','selectordinal'}:
            return None,'unsupported complex ICU argument (plural/select/style)'
        if not NAME.fullmatch(fields[0]):return None,'invalid argument name'
        fmt=fields[1] if len(fields)==2 else 'bare'
        if fmt not in {'bare','number','date','time'}:return None,'unsupported argument format'
        if fields[0] in args and args[fields[0]]!=fmt:return None,'conflicting repeated argument formats'
        args[fields[0]]=fmt;i=end+1
    if quoted:return None,'unclosed quoted literal'
    return args,None


def _metadata(meta):
    if type(meta) is not dict:raise ValueError('ARB metadata object')
    # Known informational fields are inert; no external references or commands.
    if set(meta)-{'description','placeholders','type','context'}:raise ValueError('unsupported ARB metadata')
    for name in ('description','type','context'):
        if name in meta and (not isinstance(meta[name],str) or len(meta[name])>8192):raise ValueError('metadata text')
    ph=meta.get('placeholders',{})
    if type(ph) is not dict or len(ph)>128:raise ValueError('metadata placeholder map')
    types={}
    for name,desc in ph.items():
        if not NAME.fullmatch(name) or type(desc) is not dict:raise ValueError('placeholder metadata')
        if set(desc)-{'type','example','format','optionalParameters','description','isCustomDateFormat'}:raise ValueError('unsupported placeholder metadata')
        typ=desc.get('type')
        if not isinstance(typ,str) or typ not in TYPES:raise ValueError('unknown placeholder type')
        # Custom formatting parameters are not checked by this subset.
        if any(k in desc for k in ('format','optionalParameters','isCustomDateFormat')):raise ValueError('unsupported custom formatting metadata')
        for k in ('example','description'):
            if k in desc and type(desc[k]) not in (str,int,float,bool):raise ValueError('metadata literal')
        types[name]=typ
    return types


def _catalog(locale,data):
    if type(data) is not dict or len(data)>8192:raise ValueError('catalog object')
    messages={}; meta={}; problems=[]
    for key,value in data.items():
        if key=='@@locale':
            if value!=locale:problems.append('ARB locale metadata mismatch')
        elif key.startswith('@@'):
            problems.append('unsupported global ARB metadata')
        elif key.startswith('@'):
            name=_key(key[1:]);meta[name]=_metadata(value)
        else:
            name=_key(key)
            if not isinstance(value,str) or len(value)>8192:raise ValueError('message string required')
            messages[name]=value
    if set(meta)-set(messages):problems.append('orphan message metadata')
    args={}
    for k,m in messages.items():
        result,err=placeholders(m)
        if err:problems.append(f'{k}: {err}');continue
        types=meta.get(k,{})
        if set(types)-set(result):problems.append(f'{k}: metadata names absent in message')
        for n,typ in types.items():
            if n in result and result[n] in FORMAT_TYPES and typ not in FORMAT_TYPES[result[n]]:problems.append(f'{k}: incompatible type and format {n}')
        args[k]=result
    return messages,meta,args,problems


def audit(data):
    required={'schema','base_locale','required_locales','fallback','catalogs'}
    if type(data) is not dict or set(data)!=required or data['schema']!='localization-audit-v1':raise ValueError('schema')
    base=_locale(data['base_locale']); loc=data['required_locales'];fallback=data['fallback'];catalogs=data['catalogs']
    if type(loc) is not list or not 1<=len(loc)<=128:raise ValueError('required locales')
    locales=[_locale(x) for x in loc]
    if len(set(locales))!=len(locales) or base not in locales:raise ValueError('duplicate/base locale')
    if type(catalogs) is not dict or not set(catalogs)<=set(locales):raise ValueError('unexpected catalog')
    if type(fallback) is not dict or not set(fallback)<=set(locales)-{base}:raise ValueError('fallback map')
    for k,v in fallback.items():_locale(k);_locale(v)
    parsed={l:_catalog(l,c) for l,c in catalogs.items()}; rows=[]; base_messages,base_meta,base_args,_=parsed.get(base,({}, {}, {}, []))
    for l in sorted(locales):
        issues=[]; chain=[]; seen={l};cur=l
        if l!=base:
            while cur!=base:
                nxt=fallback.get(cur)
                if nxt is None or nxt not in locales or nxt in seen:
                    issues.append('fallback missing/unknown/cyclic');break
                chain.append(nxt);seen.add(nxt);cur=nxt
                if cur not in parsed:issues.append('fallback catalog absent')
        rtl=l.split('-')[0] in RTL_LANGS or any(s in RTL_SCRIPTS for s in l.split('-'))
        if rtl:issues.append('RTL layout/visual review unsupported')
        if l not in parsed:
            issues.append('required catalog absent'); messages,meta,args={}, {}, {}
        else:
            messages,meta,args,problems=parsed[l];issues.extend(problems)
        if not base_messages:issues.append('base catalog absent or empty')
        missing=sorted(set(base_messages)-set(messages));extra=sorted(set(messages)-set(base_messages))
        if missing:issues.append('missing message keys; fallback does not certify translations')
        if extra:issues.append('extra message keys')
        for k in sorted(set(base_args)&set(args)):
            if args[k]!=base_args[k]:issues.append(f'{k}: placeholder names/formats differ')
            a=base_meta.get(k,{});b=meta.get(k,{})
            if a!=b:issues.append(f'{k}: declared placeholder types differ/missing')
        rows.append({'locale':l,'status':'HOLD' if issues else 'INVENTORY_CONSISTENT_UNVERIFIED','fallback_chain':chain,'rtl_layout_verified':False,'missing_keys':missing,'extra_keys':extra,'issues':issues})
    return {'schema':'localization-audit-result-v1','status':'HOLD' if any(r['issues'] for r in rows) else 'INVENTORY_CONSISTENT_UNVERIFIED','locales':rows,'translation_quality_verified':False,'compiled_icu_verified':False,'device_layout_verified':False,'production_ready':False,'executed':False}


def _pairs(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError('duplicate JSON key')
        d[k]=v
    return d


def main():
    try:
        raw=sys.stdin.buffer.read(2_000_001)
        if len(raw)>2_000_000:raise ValueError('size')
        data=json.loads(raw.decode('utf8'),object_pairs_hook=_pairs,parse_constant=lambda x:(_ for _ in ()).throw(ValueError('nonfinite')))
        print(json.dumps(audit(data),ensure_ascii=True,indent=2));return 0
    except (ValueError,TypeError,UnicodeError,RecursionError):
        print(json.dumps({'status':'HOLD_INVALID_PROFILE','production_ready':False,'executed':False}));return 2

if __name__=='__main__':raise SystemExit(main())

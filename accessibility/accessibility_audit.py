"""Declared accessibility snapshot diagnostic; no native UI inspection."""
import json
import math
import re
import sys

ROLES={'button','link','checkbox','radio','switch','textbox','slider','tab','menuitem','image','heading','text','group','list','listitem','dialog','progressbar','other'}
INTERACTIVE={'button','link','checkbox','radio','switch','textbox','slider','tab','menuitem'}
NAMED=INTERACTIVE|{'image','heading','dialog','progressbar'}
ID=re.compile(r'[A-Za-z_][A-Za-z0-9_.:-]{0,119}\Z')
COLOR=re.compile(r'#[0-9a-fA-F]{6}\Z')


def _num(v,low,high):
    if type(v) not in (int,float) or not math.isfinite(v) or not low<=v<=high:raise ValueError('number')
    return float(v)


def _enum(v,allowed):
    if not isinstance(v,str) or v not in allowed:raise ValueError('enum')
    return v


def _bool(v):
    if type(v) is not bool:raise ValueError('boolean')
    return v


def _color(v):
    if v is None:return None
    if not isinstance(v,str) or not COLOR.fullmatch(v):raise ValueError('opaque sRGB color required')
    return tuple(int(v[i:i+2],16)/255 for i in (1,3,5))


def _luminance(rgb):
    def linear(x):return x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4
    return sum(a*linear(b) for a,b in zip((.2126,.7152,.0722),rgb))


def _contrast(a,b):
    l1,l2=sorted((_luminance(a),_luminance(b)));return (l2+.05)/(l1+.05)


def _rect(r):
    if type(r) is not list or len(r)!=4:raise ValueError('rect')
    x,y,w,h=(_num(r[0],-1e5,1e5),_num(r[1],-1e5,1e5),_num(r[2],0,1e5),_num(r[3],0,1e5));return (x,y,w,h)


def _overlap(a,b):
    x,y,w,h=a;X,Y,W,H=b
    return max(0,min(x+w,X+W)-max(x,X))*max(0,min(y+h,Y+H)-max(y,Y))


def _node(n):
    fields={'id','role','name','enabled','hidden','clickable','keyboard_focusable','focus_order','target_rect','text_visible','text_overflow','fg','bg'}
    if type(n) is not dict or set(n)!=fields:raise ValueError('node fields')
    id=n['id'];name=n['name'];role=_enum(n['role'],ROLES)
    if not isinstance(id,str) or not ID.fullmatch(id):raise ValueError('stable node ID')
    if name is not None and (not isinstance(name,str) or len(name)>512):raise ValueError('accessible name')
    d={k:_bool(n[k]) for k in ('enabled','hidden','clickable','keyboard_focusable','text_visible')};order=n['focus_order']
    if order is not None and (type(order) is not int or not 1<=order<=2048):raise ValueError('focus order')
    return {'id':id,'role':role,'name':name,**d,'focus_order':order,'target_rect':None if n['target_rect'] is None else _rect(n['target_rect']),'text_overflow':_enum(n['text_overflow'],{'yes_reported','no_reported','unknown','not_applicable'}),'fg':_color(n['fg']),'bg':_color(n['bg'])}


def audit(data):
    fields={'schema','platform','logical_unit','policy','direction','rtl_review','snapshots'}
    if type(data) is not dict or set(data)!=fields or data['schema']!='accessibility-snapshot-v1':raise ValueError('schema')
    platform=_enum(data['platform'],{'android','ios','web','desktop','generic'});unit=_enum(data['logical_unit'],{'dp','pt','css_px','logical_px'})
    if platform in {'android','ios','web'} and unit!={'android':'dp','ios':'pt','web':'css_px'}[platform]:raise ValueError('platform logical unit mismatch')
    direction=_enum(data['direction'],{'ltr','rtl','unknown'});rtl=_enum(data['rtl_review'],{'unknown','review_reported','failure_reported','not_applicable'})
    policy=data['policy'];fields={'min_target_width','min_target_height','min_text_contrast','required_text_scales','require_keyboard_focus','overlap_min_area'}
    if type(policy) is not dict or set(policy)!=fields:raise ValueError('policy fields')
    minw=_num(policy['min_target_width'],1,256);minh=_num(policy['min_target_height'],1,256);contrast=_num(policy['min_text_contrast'],1,21);overlap=_num(policy['overlap_min_area'],.01,10000);keyboard=_bool(policy['require_keyboard_focus'])
    scales=policy['required_text_scales']
    if type(scales) is not list or not 1<=len(scales)<=8:raise ValueError('required scales')
    expected=[_num(s,.5,5) for s in scales]
    if len(set(expected))!=len(expected):raise ValueError('duplicate required scales')
    snaps=data['snapshots']
    if type(snaps) is not list or not 1<=len(snaps)<=8:raise ValueError('snapshots')
    results=[];seen_scales=set();base_ids=None;general=[]
    for s in snaps:
        if type(s) is not dict or set(s)!={'text_scale','nodes'}:raise ValueError('snapshot fields')
        scale=_num(s['text_scale'],.5,5)
        if scale in seen_scales:raise ValueError('duplicate observed text scale')
        seen_scales.add(scale)
        if type(s['nodes']) is not list or not 1<=len(s['nodes'])<=512:raise ValueError('snapshot nodes')
        nodes=[_node(n) for n in s['nodes']];issues=[];ids=set();focus={};targets=[]
        def add(id,reason,detail=None):
            item={'id':id,'reason':reason}
            if detail is not None:item['detail']=detail
            issues.append(item)
        for n in nodes:
            id=n['id'];role=n['role'];order=n['focus_order'];active=not n['hidden'] and n['enabled'];rect=n['target_rect']
            if id in ids:add(id,'duplicate stable ID')
            ids.add(id)
            if n['hidden']:
                if order is not None or n['keyboard_focusable']:add(id,'hidden node has declared keyboard focus')
                continue
            if role in NAMED or n['clickable']:
                if not n['name'] or not n['name'].strip():add(id,'missing accessible name')
            if role=='other' and n['clickable']:add(id,'clickable node has unresolved semantics')
            if n['clickable'] and role not in INTERACTIVE:add(id,'clickable role requires review')
            if active and role in INTERACTIVE and keyboard and not n['keyboard_focusable']:add(id,'interactive node lacks declared keyboard focus')
            if active and n['clickable']:
                if rect is None:add(id,'click target dimensions unavailable')
                else:
                    if rect[2]<minw or rect[3]<minh:add(id,'declared target below project policy',[rect[2],rect[3]])
                    targets.append((id,rect))
            if n['keyboard_focusable']:
                if not n['enabled']:add(id,'disabled keyboard focus requires platform review')
                if order is None:add(id,'focus order missing')
                else:
                    if order in focus:add(id,'duplicate focus rank',order)
                    focus[order]=id
            elif order is not None:add(id,'nonfocusable node has focus rank')
            if n['text_visible']:
                if n['text_overflow']=='yes_reported':add(id,'reported text overflow')
                elif n['text_overflow']!='no_reported':add(id,'text-scale overflow evidence unavailable')
                if n['fg'] is None or n['bg'] is None:add(id,'exact opaque foreground/background contrast unavailable')
                else:
                    ratio=_contrast(n['fg'],n['bg'])
                    if ratio<contrast:add(id,'declared text contrast below project policy',round(ratio,4))
        if focus and sorted(focus)!=list(range(1,len(focus)+1)):add('snapshot','focus rank sequence has gaps')
        overlaps=[]; overlap_count=0
        for i,(id,a) in enumerate(targets):
            for other,b in targets[i+1:]:
                area=_overlap(a,b)
                if area>=overlap:
                    overlap_count+=1
                    if len(overlaps)<128: overlaps.append({'ids':[id,other],'area':round(area,4)})
                    else:continue
        if overlaps:add('snapshot','click target overlap advisory (nested controls may be intentional)',{'pair_count':overlap_count,'sample_pairs':overlaps,'sample_truncated':overlap_count>len(overlaps)})
        if base_ids is None:base_ids=ids
        elif ids!=base_ids:add('snapshot','stable node inventory differs between scale snapshots; review responsive content')
        results.append({'text_scale':scale,'status':'HOLD' if issues else 'DECLARED_SNAPSHOT_CONSISTENT_UNVERIFIED','issues':issues,'node_count':len(nodes)})
    if set(expected)-seen_scales:general.append({'reason':'required text scale snapshots missing','scales':sorted(set(expected)-seen_scales)})
    if direction=='unknown':general.append({'reason':'text direction unknown'})
    if direction=='rtl' and rtl!='review_reported':general.append({'reason':'RTL actual visual review absent/reported failure'})
    if rtl=='failure_reported' and direction!='rtl':general.append({'reason':'RTL review failure reported'})
    return {'schema':'accessibility-snapshot-result-v1','status':'HOLD' if general or any(x['issues'] for x in results) else 'DECLARED_SNAPSHOT_CONSISTENT_UNVERIFIED','logical_unit':unit,'platform':platform,'general_issues':general,'snapshots':results,'screen_reader_verified':False,'device_layout_verified':False,'rtl_layout_verified':False,'actual_contrast_verified':False,'production_ready':False,'executed':False}


def _pairs(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError('duplicate JSON key')
        d[k]=v
    return d


def main():
    try:
        raw=sys.stdin.buffer.read(4_000_001)
        if len(raw)>4_000_000:raise ValueError('size')
        data=json.loads(raw.decode('utf8'),object_pairs_hook=_pairs,parse_constant=lambda _ :(_ for _ in ()).throw(ValueError('nonfinite')))
        print(json.dumps(audit(data),indent=2));return 0
    except (ValueError,TypeError,UnicodeError,RecursionError,OverflowError):
        print(json.dumps({'status':'HOLD_INVALID_PROFILE','executed':False,'production_ready':False}));return 2

if __name__=='__main__':raise SystemExit(main())

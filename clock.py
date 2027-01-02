"""Episode plan: exact rational timeline, no media reads or execution."""
from fractions import Fraction
import re

ID=re.compile(r'[a-z][a-z0-9_-]{0,63}\Z');SHA=re.compile(r'[0-9a-f]{64}\Z')
LICENSE={'CC0-1.0','CC-BY-4.0','MIT','Apache-2.0','USER_AUTHORIZED'}
MAX_FRAMES=10_000_000

def ident(v):
    if type(v) is not str or not ID.fullmatch(v):raise ValueError('identifier')
    return v

def count(v,lo=0,hi=MAX_FRAMES):
    if type(v) is not int or not lo<=v<=hi:raise ValueError('frame range')
    return v

def fps(v):
    if type(v) is not dict or set(v)!={'num','den'}:raise ValueError('rate')
    return Fraction(count(v['num'],1,120000),count(v['den'],1,10000))

def digest(v):
    if type(v) is not str or not SHA.fullmatch(v):raise ValueError('source digest')
    return v

def validate(data):
    if type(data) is not dict or set(data)!={'schema','episode_id','fps','assets','chapters'} or data['schema']!='long-episode-v1':raise ValueError('schema')
    ident(data['episode_id']);rate=fps(data['fps'])
    if not Fraction(1)<=rate<=Fraction(120):raise ValueError('unsupported rate')
    if type(data['assets']) is not list or not 1<=len(data['assets'])<=256 or type(data['chapters']) is not list or not 1<=len(data['chapters'])<=512:raise ValueError('asset/chapter count')
    assets={}
    for a in data['assets']:
        if type(a) is not dict or set(a)!={'id','source_sha256','proxy_sha256','frames','fps','license','source_provenance'}:raise ValueError('asset fields')
        key=ident(a['id']);digest(a['source_sha256']);digest(a['proxy_sha256']);count(a['frames'],1)
        if key in assets or fps(a['fps'])!=rate or a['license'] not in LICENSE or a['source_provenance'] not in ('original_synthetic','user_authorized','declared_external'):raise ValueError('asset identity/license/clock')
        assets[key]=a
    at=0;rows=[];chapters=[];shot_ids=set();chapter_ids=set()
    for ch in data['chapters']:
        if type(ch) is not dict or set(ch)!={'id','shots'}:raise ValueError('chapter fields')
        key=ident(ch['id'])
        if key in chapter_ids or type(ch['shots']) is not list or not ch['shots']:raise ValueError('chapter duplicate/empty')
        chapter_ids.add(key);start=at
        for shot in ch['shots']:
            if len(rows)>=10000 or type(shot) is not dict or set(shot)!={'id','asset','source_in','source_out','timeline_in','timeline_out'}:raise ValueError('shot fields/count')
            sid=ident(shot['id']);asset=assets.get(ident(shot['asset']))
            if sid in shot_ids or asset is None:raise ValueError('shot duplicate/missing asset')
            shot_ids.add(sid);a,b=count(shot['source_in']),count(shot['source_out']);t,u=count(shot['timeline_in']),count(shot['timeline_out'])
            if not a<b<=asset['frames'] or t!=at or u-t!=b-a:raise ValueError('noncontiguous or mismatched source/timeline interval')
            rows.append({**shot,'chapter':key});at=u
        chapters.append({'id':key,'start_frame':start,'end_frame':at})
    duration=Fraction(at,1)/rate
    return {'schema':'long-episode-plan-v1','episode_id':data['episode_id'],'fps':{'num':rate.numerator,'den':rate.denominator},'frames':at,'duration_seconds':{'num':duration.numerator,'den':duration.denominator},'chapters':chapters,'shots':rows,'asset_identity_verified':False,'licenses_independently_verified':False,'rendered':False,'production_ready':False}

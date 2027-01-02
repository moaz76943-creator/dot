"""Offline declared editorial contract; no fetch, translation, or release authority."""
from audio_clock import clock_plan
from clock import validate,digest,ident
from checkpoint import _canonical,_sha,_directory,_read,_write,_exists
from urllib.parse import urlsplit
import json,os,stat,tempfile,unicodedata

MAX_RAW=2_000_000
MAX_CUES=20000

def fields(x,keys):
    if type(x) is not dict or set(x)!=set(keys):raise ValueError('contract fields')
    return x
def seq(x,n,minimum=0):
    if type(x) is not list or not minimum<=len(x)<=n:raise ValueError('inventory bound')
    return x
def integer(x,lo,hi):
    if type(x) is not int or not lo<=x<=hi:raise ValueError('integer bound')
    return x
def plain(x,n):
    if type(x) is not str or not 1<=len(x)<=n or x!=x.strip() or any(unicodedata.category(c).startswith(('C','Zl','Zp')) or c in '<>&' for c in x):raise ValueError('plain label required')
    return x
def https(x):
    plain(x,500)
    if any(c.isspace() for c in x) or chr(92) in x:raise ValueError('reference URI whitespace')
    u=urlsplit(x)
    if u.scheme!='https' or not u.hostname or u.username is not None or u.password is not None or u.fragment or u.port not in (None,443):raise ValueError('declared HTTPS reference only')
    return x
def unique(rows,limit):
    out={}
    for a in seq(rows,limit):
        if type(a) is not dict:raise ValueError('record')
        k=ident(a.get('id'))
        if k in out:raise ValueError('duplicate identity')
        out[k]=a
    return out
def parse(raw):
    if type(raw) is not bytes or not 1<=len(raw)<=MAX_RAW:raise ValueError('manifest bytes')
    def pairs(p):
        o={}
        for k,v in p:
            if k in o:raise ValueError('duplicate JSON key')
            o[k]=v
        return o
    return json.loads(raw.decode('utf8'),object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite number')))
def rect(v,w,h):
    if type(v) is not list or len(v)!=4:raise ValueError('layout rectangle')
    a,b,c,d=(integer(x,0,max(w,h)) for x in v)
    if not 0<=a<c<=w or not 0<=b<d<=h:raise ValueError('layout bounds')
    return (a,b,c,d)
def inside(a,b):return b[0]<=a[0]<a[2]<=b[2] and b[1]<=a[1]<a[3]<=b[3]
def overlap(a,b):return max(a[0],b[0])<min(a[2],b[2]) and max(a[1],b[1])<min(a[3],b[3])
def layout(x):
    fields(x,('title','thumbnail_title','canvas','safe_rect','title_rect','subject_rect','thumbnail_asset_id'))
    plain(x['title'],100);plain(x['thumbnail_title'],60);ident(x['thumbnail_asset_id'])
    if type(x['canvas']) is not list or len(x['canvas'])!=2:raise ValueError('canvas')
    w,h=[integer(v,64,4096) for v in x['canvas']]
    safe=rect(x['safe_rect'],w,h);t=rect(x['title_rect'],w,h);s=rect(x['subject_rect'],w,h)
    if not inside(t,safe) or not inside(s,safe) or overlap(t,s):raise ValueError('layout safe zone or subject collision')
    return x
def ms_string(n):
    h,rem=divmod(n,3600000);m,rem=divmod(rem,60000);s,ms=divmod(rem,1000)
    return f'{h:02d}:{m:02d}:{s:02d},{ms:03d}'
def srt(rows,sr):
    lines=[]
    for i,c in enumerate(rows,1):
        a,b=c['start_sample']*1000//sr,c['end_sample']*1000//sr
        if a>=b:raise ValueError('cue submillisecond collapse')
        lines += [str(i),f'{ms_string(a)} --> {ms_string(b)}',c['text'],'']
    return ('\n'.join(lines)+'\n').encode('utf8') if lines else b''
def editorial_plan(raw):
    x=parse(raw);fields(x,('schema','audio_clock','sources','claims','asset_rights','shot_notes','cues','layout'))
    if x['schema']!='long-editorial-v1':raise ValueError('schema')
    ap=clock_plan(x['audio_clock']);ep=x['audio_clock']['episode'];p=validate(ep);sr=ap['sample_rate']
    def samples(f):return f*sr*p['fps']['den']//p['fps']['num']
    assets={a['id']:a for a in ep['assets']};shots={s['id']:s for s in p['shots']}
    src=unique(x['sources'],512);claims=unique(x['claims'],1000)
    for a in src.values():
        fields(a,('id','url','publisher','document_sha256','retrieved_date','evidence_excerpt'))
        https(a['url']);plain(a['publisher'],120);digest(a['document_sha256']);plain(a['evidence_excerpt'],400)
        import datetime
        if type(a['retrieved_date']) is not str or datetime.date.fromisoformat(a['retrieved_date']).isoformat()!=a['retrieved_date']:raise ValueError('source date')
    for a in claims.values():
        fields(a,('id','statement','source_ids','editorial_scope'))
        plain(a['statement'],300);ids=seq(a['source_ids'],16,1)
        if len(set(ident(i) for i in ids))!=len(ids) or not set(ids)<=set(src) or a['editorial_scope'] not in ('factual','qualified','illustrative'):raise ValueError('claim source binding')
    rights=unique(x['asset_rights'],256)
    if set(rights)!=set(assets):raise ValueError('asset rights coverage')
    for k,a in rights.items():
        fields(a,('id','asset_sha256','rights_evidence_sha256','license','origin','attribution','commercial_use_declared'))
        b=assets[k]
        if digest(a['asset_sha256'])!=b['source_sha256'] or a['license']!=b['license'] or a['origin']!=b['source_provenance'] or a['commercial_use_declared'] is not True:raise ValueError('asset rights declaration mismatch')
        digest(a['rights_evidence_sha256'])
        plain(a['attribution'],300)
    notes=unique(x['shot_notes'],10000)
    if set(notes)!=set(shots):raise ValueError('shot editorial coverage')
    seen_claims=set()
    for k,a in notes.items():
        fields(a,('id','claim_ids','visual_intent','visual_role'))
        plain(a['visual_intent'],300)
        ids=seq(a['claim_ids'],32)
        if len(set(ident(i) for i in ids))!=len(ids) or not set(ids)<=set(claims) or a['visual_role'] not in ('illustrative','synthetic','documentary'):raise ValueError('shot claim binding')
        if a['visual_role']=='synthetic' and (ids or assets[shots[k]['asset']]['source_provenance']!='original_synthetic'):raise ValueError('synthetic role mismatch')
        if a['visual_role']=='documentary' and not ids:raise ValueError('documentary claim references required')
        seen_claims.update(ids)
    if seen_claims!=set(claims):raise ValueError('unassigned claim')
    cue_rows=[];seen=set();at=0
    for a in seq(x['cues'],MAX_CUES):
        fields(a,('id','shot_id','start_sample','end_sample','text','kind'))
        k=ident(a['id']);sid=ident(a['shot_id'])
        if k in seen or sid not in shots:raise ValueError('cue identity/shot')
        seen.add(k);shot=shots[sid];lo,hi=samples(shot['timeline_in']),samples(shot['timeline_out'])
        b=integer(a['start_sample'],lo,hi);e=integer(a['end_sample'],lo,hi)
        if not at<=b<e:raise ValueError('cue overlap/order')
        if a['kind'] not in ('synthetic_label','narration_caption') or (a['kind']=='synthetic_label' and notes[sid]['visual_role']!='synthetic'):raise ValueError('cue kind')
        plain(a['text'],160)
        cue_rows.append({**a,'chapter_id':shot['chapter']});at=e
    lay=layout(x['layout'])
    if lay['thumbnail_asset_id'] not in rights:raise ValueError('thumbnail asset rights')
    captions=srt(cue_rows,sr)
    chapters=[{'id':ch['id'],'start_sample':ch['start']['sample'],'end_sample':ch['end']['sample']} for ch in ap['chapters']]
    result={'schema':'editorial-plan-v1','manifest_sha256':_sha(raw),'canonical_content_sha256':_sha(_canonical(x)),'sample_rate':sr,'total_samples':ap['total_samples'],'frames':p['frames'],'chapters':chapters,'cues':cue_rows,'srt_sha256':_sha(captions),'cue_time_rounding':'absolute sample clock floor to milliseconds; less than 1ms loss','layout_declared_only':True,'claim_sources_independently_verified':False,'asset_rights_independently_verified':False,'actual_caption_pixels_verified':False,'actual_narration_verified':False,'production_ready':False}
    return result,captions

def resume_sidecars(scratch,raw):
    """Atomic same-host private fixture directory; no arbitrary directory inputs."""
    if type(scratch) is not tempfile.TemporaryDirectory:raise ValueError('scratch fixture required')
    from pathlib import Path
    p=Path(scratch.name)
    if p.parent.resolve()!=Path(tempfile.gettempdir()).resolve() or p.resolve()!=p.absolute() or p.is_symlink():raise ValueError('isolated scratch required')
    parent=os.open(p,os.O_DIRECTORY|os.O_NOFOLLOW|os.O_RDONLY)
    try:
        st=os.fstat(parent)
        if stat.S_IMODE(st.st_mode)!=0o700 or st.st_uid!=os.getuid():raise ValueError('private owner scratch required')
        plan,caption=editorial_plan(raw);key=plan['manifest_sha256']
        expected={'manifest.json':raw,'plan.json':_canonical(plan),'captions.srt':caption}
        if not _exists(parent,key):
            # Exclusive per-key claim; interrupted build stops until operator reviews,
            # no automatic removal/overwrite. Only a final renamed bundle is reusable.
            pending='pending-'+key
            try:os.mkdir(pending,0o700,dir_fd=parent)
            except FileExistsError:return {'state':'INTERRUPTED_OR_CONCURRENT_HOLD','manifest_sha256':key}
            d=_directory(parent,pending)
            try:
                for n,b in expected.items():_write(d,n,b)
                os.fsync(d)
            finally:os.close(d)
            if _exists(parent,key):return {'state':'CONCURRENT_HOLD','manifest_sha256':key}
            os.rename(pending,key,src_dir_fd=parent,dst_dir_fd=parent);os.fsync(parent)
            state='CREATED'
        else:state='REUSED_EXACT'
        d=_directory(parent,key)
        try:
            if sorted(os.listdir(d))!=sorted(expected) or any(_read(d,n,4_000_000)!=b for n,b in expected.items()):raise ValueError('sidecar identity mismatch')
        finally:os.close(d)
        return {'state':state,'manifest_sha256':key,'artifacts':{n:_sha(b) for n,b in expected.items()},'production_ready':False}
    finally:os.close(parent)

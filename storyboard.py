"""V1.5 offline shot-clock/phone review index; never opens files or external links."""
import hashlib,html,json
from fractions import Fraction
from editorial import parse,fields,seq,plain,unique,integer,editorial_plan
from clock import validate,digest,ident,fps
MAX_PROXY_BYTES=8_000_000
ACTIONS={'local_translation','rigid_rotation','articulated_motion','local_deformation','material_state_change','physical_reveal','comparative_motion'}
OTHER={'camera_only','static_context','unknown'}
ROLES={'hook','context','explanation','comparison','solution','payoff'}
def sha(b):return hashlib.sha256(b).hexdigest()
def display_clock(frame,rate):
    ms=Fraction(frame*1000,1)/rate
    f=ms.numerator//ms.denominator
    h,r=divmod(f,3600000);m,r=divmod(r,60000);s,ms=divmod(r,1000)
    return f'{h:02d}:{m:02d}:{s:02d}.{ms:03d}'
def rational(fr):return {'num':fr.numerator,'den':fr.denominator}

def review_index(raw,admitted_proxy_bytes=None):
    """Admitted bytes are explicitly provided by caller, never auto-read.
    
    Local links require an exact byte/hash/size match and trusted prior admission.
    This routine does not decode video or verify admission authority.
    """
    x=parse(raw);fields(x,('schema','editorial','shot_reviews','chapter_proxies'))
    if x['schema']!='long-storyboard-v1':raise ValueError('storyboard schema')
    eraw=json.dumps(x['editorial'],sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
    ep,_=editorial_plan(eraw)
    base=x['editorial']['audio_clock']['episode'];p=validate(base);rate=Fraction(p['fps']['num'],p['fps']['den']);sr=ep['sample_rate']
    shots={s['id']:s for s in p['shots']};chapters={c['id']:c for c in p['chapters']}
    notes={a['id']:a for a in x['editorial']['shot_notes']};claims={a['id']:a for a in x['editorial']['claims']};sources={a['id']:a for a in x['editorial']['sources']}
    rights={a['id']:a for a in x['editorial']['asset_rights']}
    records=unique(x['shot_reviews'],10000)
    if set(records)!=set(shots):raise ValueError('shot coverage')
    out=[];issues=[]
    for id,s in shots.items():
        r=records[id];fields(r,('id','role','context','action_kind','action_start','action_end','visible_result','observation'))
        if r['role'] not in ROLES or r['action_kind'] not in ACTIONS|OTHER:raise ValueError('role/action')
        plain(r['context'],180);plain(r['visible_result'],300)
        a,b=s['timeline_in'],s['timeline_out'];aa=integer(r['action_start'],a,b-1);ab=integer(r['action_end'],a+1,b)
        if aa>=ab:raise ValueError('action interval')
        o=fields(r['observation'],('state','artifact_sha256','first_frame','last_frame','first_visible_change_frame','relative_actor_motion_observed','subject_preserved','note'))
        if o['state'] not in ('planned','decoded_reviewed','unknown') or type(o['relative_actor_motion_observed']) is not bool or type(o['subject_preserved']) is not bool:raise ValueError('observation declaration')
        plain(o['note'],300)
        if o['state']=='decoded_reviewed':
            digest(o['artifact_sha256'])
            f=integer(o['first_frame'],a,b-1);l=integer(o['last_frame'],f,b-1)
            if o['relative_actor_motion_observed']:
                integer(o['first_visible_change_frame'],max(aa,f),min(ab-1,l))
            elif o['first_visible_change_frame'] is not None:raise ValueError('unexpected observed change')
        else:
            if any(o[k] is not None for k in ('artifact_sha256','first_frame','last_frame','first_visible_change_frame')) or o['relative_actor_motion_observed'] or o['subject_preserved']:raise ValueError('unreviewed observation cannot assert evidence')
        actual=o['state']=='decoded_reviewed' and o['relative_actor_motion_observed'] and o['subject_preserved'] and r['action_kind'] in ACTIONS
        if r['action_kind'] in ACTIONS and not actual:issues.append(f'{id}:LOCAL_ACTION_NOT_DEMONSTRATED')
        if r['action_kind'] in OTHER and o['relative_actor_motion_observed']:issues.append(f'{id}:CAMERA_OR_CONTEXT_MISLABELED')
        if o['state']!='decoded_reviewed':issues.append(f'{id}:DECODED_REVIEW_PENDING')
        if o['state']=='decoded_reviewed' and not o['subject_preserved']:issues.append(f'{id}:SUBJECT_NOT_PRESERVED')
        src=rights[s['asset']];cids=notes[id]['claim_ids']
        out.append({'id':id,'chapter':s['chapter'],'role':r['role'],'context':r['context'],'timeline_in':a,'timeline_out':b,'start_seconds':rational(Fraction(a,1)/rate),'end_seconds':rational(Fraction(b,1)/rate),'display_start':display_clock(a,rate),'display_end':display_clock(b,rate),'start_sample':Fraction(a*sr,1).__floordiv__(rate),'end_sample':Fraction(b*sr,1).__floordiv__(rate),'source_asset_id':s['asset'],'source_in':s['source_in'],'source_out':s['source_out'],'source_sha256':src['asset_sha256'],'license_declared':src['license'],'rights_evidence_sha256':src['rights_evidence_sha256'],'claims':[{'id':k,'statement':claims[k]['statement'],'source_ids':claims[k]['source_ids']}for k in cids],'action_kind':r['action_kind'],'action_start':aa,'action_end':ab,'visible_result':r['visible_result'],'local_action_observed_declared':actual,'observation':o})
    # Link only chapter-specific proxy artifacts with exact byte identity,
    # no URL, traversal, encoded path, arbitrary suffix, or unadmitted path.
    proxies=unique(x['chapter_proxies'],512) if x['chapter_proxies'] else {}
    if type(x['chapter_proxies']) is not list or not set(proxies)<=set(chapters):raise ValueError('proxy chapter identity')
    actual_map={} if admitted_proxy_bytes is None else admitted_proxy_bytes
    if type(actual_map) is not dict or len(actual_map)>len(proxies):raise ValueError('admitted proxy map')
    if not set(actual_map)<=set(proxies):raise ValueError('unlisted admitted artifact')
    total=0;chout=[]
    for id,c in chapters.items():
        a,b=c['start_frame'],c['end_frame'];f=proxies.get(id);link=None;state='NO_PROXY_ADMITTED';pr=None
        if f is not None:
            fields(f,('id','relative_path','sha256','bytes','frames','fps','admission_receipt_sha256'))
            expected_path=f'artifacts/{ident(id)}.mp4'
            if f['relative_path']!=expected_path:raise ValueError('proxy path not allowed')
            digest(f['sha256']);digest(f['admission_receipt_sha256']);integer(f['bytes'],1,MAX_PROXY_BYTES)
            if type(f['frames'])is not int or f['frames']!=b-a or fps(f['fps'])!=rate or f['fps']!=p['fps']:raise ValueError('proxy clock declaration')
            if id in actual_map:
                buf=actual_map[id]
                if type(buf)is not bytes or len(buf)!=f['bytes'] or sha(buf)!=f['sha256']:raise ValueError('proxy bytes mismatch')
                total+=len(buf)
                if total>MAX_PROXY_BYTES:raise ValueError('proxy aggregate budget')
                link=expected_path;state='ADMITTED_BYTES_MATCH_DECLARED_RECEIPT_ONLY'
            else:state='PROXY_DECLARED_NOT_ADMITTED'
            pr={'sha256':f['sha256'],'frames':f['frames'],'admission_receipt_sha256':f['admission_receipt_sha256']}
        if not link:issues.append(f'{id}:NO_VERIFIED_LOCAL_PROXY_LINK')
        chout.append({'id':id,'start_frame':a,'end_frame':b,'display_start':display_clock(a,rate),'display_end':display_clock(b,rate),'start_sample':Fraction(a*sr,1).__floordiv__(rate),'end_sample':Fraction(b*sr,1).__floordiv__(rate),'proxy_state':state,'proxy_link':link,'proxy_declaration':pr,'shot_ids':[s['id']for s in out if s['chapter']==id]})
    return {'schema':'long-phone-review-index-v1','input_sha256':sha(raw),'editorial_canonical_sha256':ep['canonical_content_sha256'],'episode_id':p['episode_id'],'title':x['editorial']['layout']['title'],'fps':p['fps'],'frames':p['frames'],'sample_rate':sr,'total_samples':ep['total_samples'],'duration_exact_seconds':p['duration_seconds'],'chapters':chout,'shots':out,'sources':[{'id':k,'publisher':s['publisher'],'document_sha256':s['document_sha256'],'retrieved_date':s['retrieved_date']}for k,s in sources.items()],'issues':issues,'actual_motion_verified':False,'actual_proxy_decode_verified':False,'actual_phone_playback_verified':False,'production_ready':False,'published':False}

def html_index(index):
    """Only accepts our validated index shape. No script, external resource, or
    media embedding. Even the relative links are reconstructed from strict IDs."""
    if type(index)is not dict or index.get('schema')!='long-phone-review-index-v1' or index.get('production_ready') is not False:raise ValueError('validated index required')
    esc=lambda x:html.escape(str(x),quote=True)
    lines=['<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; base-uri \'none\'; form-action \'none\'"><title>Episode review index</title><style>body{max-width:55rem;margin:auto;padding:1rem;font:16px/1.5 system-ui,sans-serif;background:#101820;color:#f2f5f7;overflow-wrap:anywhere}h1,h2{line-height:1.2}article,section{border:1px solid #586976;border-radius:10px;padding:.9rem;margin:1rem 0}a{color:#bde1ff}small{color:#c9d2db}.hold{color:#ffdb98}code{font-size:.8rem}</style>','<body><h1>'+esc(index['title'])+'</h1>','<p class="hold">Review declarations only. No actual playback, narration, image quality or publication verified.</p>',f'<p>{esc(index["frames"])} frames · {esc(index["sample_rate"])} Hz · {esc(index["duration_exact_seconds"])} seconds (rational)</p>']
    shots={r['id']:r for r in index['shots']}
    for ch in index['chapters']:
        id=ident(ch['id']);lines.append(f'<section><h2>{esc(id)} · {esc(ch["display_start"])}–{esc(ch["display_end"])}</h2><p>{esc(ch["proxy_state"])}</p>')
        link=ch['proxy_link']
        if link is not None:
            if link!=f'artifacts/{id}.mp4' or ch['proxy_state']!='ADMITTED_BYTES_MATCH_DECLARED_RECEIPT_ONLY':raise ValueError('invalid admitted link')
            lines.append(f'<p><a href="{esc(link)}">Open admitted local chapter proxy (decode not certified)</a></p>')
        for sid in ch['shot_ids']:
            s=shots[sid];lines.append(f'<article><h3>{esc(sid)} · {esc(s["display_start"])}–{esc(s["display_end"])}</h3><p>{esc(s["role"])} · {esc(s["context"])}</p><p>Action: {esc(s["action_kind"])} · {esc(s["visible_result"])}</p><p>Observation: {esc(s["observation"]["state"])}; local motion declared: {esc(s["local_action_observed_declared"])}</p><p><small>Asset: {esc(s["source_asset_id"])} · license declared: {esc(s["license_declared"])} · IN/OUT {esc(s["source_in"])}–{esc(s["source_out"])}</small></p>')
            for claim in s['claims']:lines.append(f'<p>Claim: {esc(claim["statement"])} (sources: {esc(", ".join(claim["source_ids"]))})</p>')
            lines.append('</article>')
        lines.append('</section>')
    lines.append('<h2>Source declarations</h2><ul>')
    for source in index['sources']:lines.append(f'<li>{esc(source["id"])} · {esc(source["publisher"])} · {esc(source["retrieved_date"])} · <code>{esc(source["document_sha256"])}</code></li>')
    lines.append('</ul><h2>Open review items</h2><ul>')
    for issue in index['issues']:lines.append(f'<li class="hold">{esc(issue)}</li>')
    lines.append('</ul></body></html>')
    return '\n'.join(lines)+'\n'

def render_phone_html(raw,admitted_proxy_bytes=None):
    """Preferred public entry point: validate input and admissions, then render."""
    return html_index(review_index(raw,admitted_proxy_bytes))

"""Data-only editorial reference-style review, NOT a release or visual gate."""
import hashlib,json,re,unicodedata
MAX_BYTES=1_000_000
MAX_FRAMES=18000
FLAGS=('readable_title','label_clear_of_title','caption_clear_of_subject','no_baked_text','correct_layer_order','context_variety','meaningful_hook','visible_payoff','natural_transitions','no_camera_only_as_action','no_unwanted_content','sound_reviewed','no_forbidden_music','owner_feedback_addressed')
ACTIONS={'local_translation','rigid_rotation','articulated_motion','local_deformation','material_state_change','physical_reveal','comparative_motion'}
ROLES={'hook','explanation','comparison','solution','payoff','context'}
ID=re.compile(r'[a-z][a-z0-9_-]{0,63}\Z')
SHA=re.compile(r'[a-f0-9]{64}\Z')

def require(ok,reason):
    if not ok:raise ValueError(reason)
def fields(x,keys):
    require(type(x)is dict and set(x)==set(keys),'invalid record fields')
    return x
def ident(x):
    require(type(x)is str and ID.fullmatch(x) is not None,'invalid identifier');return x
def sha(x):
    require(type(x)is str and SHA.fullmatch(x) is not None,'invalid declared digest');return x
def string(x,n=300):
    require(type(x)is str and 1<=len(x)<=n and x==x.strip() and not any(unicodedata.category(c).startswith('C') for c in x),'invalid plain observation');return x
def integer(x,a,b):
    require(type(x)is int and a<=x<=b,'integer range');return x
def inventory(x,n,keys):
    require(type(x)is list and 0<len(x)<=n,'inventory size')
    out={}
    for r in x:
        fields(r,keys);k=ident(r['id']);require(k not in out,'duplicate id');out[k]=r
    return out
def rect(x):
    require(type(x)is list and len(x)==4,'ROI shape')
    a,b,c,d=[integer(v,0,1920) for v in x]
    require(0<=a<c<=1080 and 0<=b<d<=1920,'ROI outside exact canvas')
    return (a,b,c,d)
def overlap(a,b):return max(a[0],b[0])<min(a[2],b[2]) and max(a[1],b[1])<min(a[3],b[3])
def parse(raw):
    require(type(raw)is bytes and 1<=len(raw)<=MAX_BYTES,'bounded input')
    def pairs(p):
        d={}
        for k,v in p:
            require(k not in d,'duplicate JSON key');d[k]=v
        return d
    return json.loads(raw.decode('utf8'),object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite number')))
def review(raw):
    x=parse(raw)
    fields(x,('schema','frames','fps','style','assets','shots','transition_observations','feedback','review'))
    require(x['schema']=='reference-style-review-v1','schema')
    n=integer(x['frames'],1,MAX_FRAMES);require(type(x['fps'])is int and x['fps']==30,'fixed 30fps reference clock')
    s=fields(x['style'],('profile','variation_authorized','variation_note','canvas','asset_fit','title_px','title_top','label_px','badge_px','note_px','word_caption_px','label_dynamic_below_title','layer_state_reset'))
    require(s['canvas']==[1080,1920],'reference canvas')
    require(type(s['variation_authorized'])is bool and type(s['label_dynamic_below_title'])is bool and type(s['layer_state_reset'])is bool,'style boolean')
    require(type(s['variation_note'])is str and len(s['variation_note'])<=300,'variation note')
    require(s['profile'] in ('photo_director_reference','approved_alternative'),'profile')
    reasons=[];advisories=[]
    default={'asset_fit':'contain','title_px':78,'title_top':80,'label_px':49,'badge_px':40,'note_px':34,'word_caption_px':94}
    for k in ('title_px','title_top','label_px','badge_px','note_px','word_caption_px'):integer(s[k],1,500)
    require(s['asset_fit'] in ('contain','cover','native_3d'),'asset fit')
    if s['profile']=='photo_director_reference' and any(s[k]!=v for k,v in default.items()):reasons.append('REFERENCE_LAYOUT_VARIATION_NOT_AUTHORIZED')
    if s['profile']=='approved_alternative':
        if not s['variation_authorized'] or not s['variation_note'].strip():reasons.append('ALTERNATIVE_REQUIRES_OWNER_APPROVAL')
    if not s['layer_state_reset']:reasons.append('NO_ABSOLUTE_FRAME_LAYER_RESET')
    if not s['label_dynamic_below_title']:reasons.append('LABEL_TITLE_CLEARANCE_NOT_DECLARED')
    assets=inventory(x['assets'],256,('id','sha256','origin','rights_declared','subject'))
    for r in assets.values():
        sha(r['sha256']);string(r['subject']);require(r['origin'] in ('original_photo','authorized_photo','original_geometry','authorized_geometry'),'asset origin')
        require(type(r['rights_declared'])is bool,'rights declaration')
        if not r['rights_declared']:reasons.append('ASSET_RIGHTS_UNKNOWN')
    shots=inventory(x['shots'],512,('id','start_frame','end_frame','role','context','asset_ids','action','action_start','action_end','subject_roi','protected_roi','visible_result','evidence','title_rect','label_rect','caption_rect'))
    at=0;contexts=set();hook=False;local_actions=0;payoff=False
    for shot in shots.values():
        a=integer(shot['start_frame'],0,n);b=integer(shot['end_frame'],0,n)
        require(a==at and a<b,'noncontiguous shot clock');at=b
        role=shot['role'];require(role in ROLES,'role');context=string(shot['context']);contexts.add(context)
        ids=shot['asset_ids'];require(type(ids)is list and 1<=len(ids)<=16,'shot asset inventory')
        require(len(set(ident(k)for k in ids))==len(ids) and set(ids)<=set(assets),'missing/duplicate asset')
        kind=shot['action'];require(kind in ACTIONS|{'camera_only','static_context','unknown'},'action')
        action_a=integer(shot['action_start'],a,b-1);action_b=integer(shot['action_end'],a+1,b)
        require(action_a<action_b,'action interval')
        subj=rect(shot['subject_roi']);protected=rect(shot['protected_roi']);title=rect(shot['title_rect']);label=rect(shot['label_rect']);caption=rect(shot['caption_rect'])
        if overlap(title,label) or label[1]<title[3]:reasons.append('TITLE_LABEL_COLLISION')
        if any(overlap(protected,r)for r in (title,label,caption)):reasons.append('PROTECTED_REGION_OCCLUDED')
        if overlap(subj,caption):reasons.append('SUBJECT_CAPTION_COLLISION')
        result=string(shot['visible_result']);ev=fields(shot['evidence'],('state','artifact_sha256','first_frame','last_frame','relative_actor_motion_observed','first_visible_change_frame','protected_region_preserved','observation'))
        require(ev['state'] in ('planned','decoded_reviewed','unknown'),'evidence state')
        for k in ('relative_actor_motion_observed','protected_region_preserved'):require(type(ev[k])is bool,'evidence boolean')
        first=integer(ev['first_frame'],a,b-1);last=integer(ev['last_frame'],a,b-1)
        require(first<=last,'evidence frame order')
        string(ev['observation'])
        change=ev['first_visible_change_frame']
        if ev['relative_actor_motion_observed']:
            integer(change,action_a,action_b-1);require(first<=change<=last,'visible action witness outside evidence')
        else:require(change is None,'unobserved change frame')
        if ev['state']=='decoded_reviewed':sha(ev['artifact_sha256'])
        else:
            require(ev['artifact_sha256'] is None,'unreviewed digest must be null')
            reasons.append('DECODED_SHOT_REVIEW_MISSING')
        actual=ev['state']=='decoded_reviewed' and ev['relative_actor_motion_observed'] and ev['protected_region_preserved'] and kind in ACTIONS and first<=action_a<action_b<=last+1
        if kind in ACTIONS:
            if actual:local_actions+=1
            else:reasons.append('LOCAL_ACTION_NOT_DEMONSTRATED')
        elif ev['relative_actor_motion_observed']:reasons.append('CAMERA_OR_STATIC_MISLABELED_ACTION')
        if ev['state']=='decoded_reviewed' and not ev['protected_region_preserved']:reasons.append('PROTECTED_REGION_NOT_PRESERVED')
        if role=='hook' and a<60 and actual and change<60:hook=True
        if role=='payoff' and ev['state']=='decoded_reviewed' and (actual or kind=='static_context'):payoff=True
        if b-a>120 and kind in ('camera_only','static_context','unknown'):advisories.append('LONG_CONTEXT_REVIEW:'+shot['id'])
    require(at==n,'terminal clock')
    if not hook:reasons.append('FIRST_TWO_SECONDS_NO_VERIFIED_LOCAL_HOOK_ACTION')
    if not payoff:reasons.append('PAYOFF_NOT_REVIEWED')
    if local_actions<1:reasons.append('NO_LOCAL_ACTION_REVIEWED')
    if len(contexts)<2:reasons.append('CONTEXT_VARIETY_MISSING')
    trans=x['transition_observations'];require(type(trans)is list and len(trans)<=len(shots)-1,'transition inventory')
    ids=list(shots);seen=set()
    for t in trans:
        fields(t,('from_shot','to_shot','kind','duration_frames','decoded_reviewed','no_unintended_layer','observation'))
        f,g=ident(t['from_shot']),ident(t['to_shot'])
        require(f in shots and g in shots and ids.index(g)==ids.index(f)+1 and g not in seen,'transition adjacency/duplicate');seen.add(g)
        require(t['kind'] in ('wipe','cut','motivated_reveal','other'),'transition kind')
        d=integer(t['duration_frames'],0,120)
        require((t['kind']=='cut' and d==0) or (t['kind']!='cut' and 1<=d<=min(shots[f]['end_frame']-shots[f]['start_frame'],shots[g]['end_frame']-shots[g]['start_frame'])),'transition duration')
        require(type(t['decoded_reviewed'])is bool and type(t['no_unintended_layer'])is bool,'transition evidence boolean');string(t['observation'])
        if not t['decoded_reviewed'] or not t['no_unintended_layer']:reasons.append('TRANSITION_NOT_REVIEWED_OR_LAYER_DEFECT')
        if t['kind']=='wipe' and not 21<=d<=30:advisories.append('WIPE_OUTSIDE_REFERENCE_RANGE:'+g)
    if len(seen)!=len(shots)-1:reasons.append('TRANSITION_EVIDENCE_MISSING')
    fb=fields(x['feedback'],('state','summary','response'))
    require(fb['state'] in ('owner_feedback_applied','owner_approved_alternative','no_prior_feedback','unresolved'),'feedback state')
    string(fb['summary']);string(fb['response'])
    if fb['state']=='unresolved':reasons.append('OWNER_FEEDBACK_UNRESOLVED')
    if s['profile']=='approved_alternative' and fb['state']!='owner_approved_alternative':reasons.append('ALTERNATIVE_OWNER_FEEDBACK_MISSING')
    r=fields(x['review'],('reviewer_kind','reviewed_candidate_sha256','observations','qualitative_decision','owner_signoff'))
    require(r['reviewer_kind'] in ('independent_human','owner','agent_only','none'),'reviewer')
    require(r['qualitative_decision'] in ('accept_for_review','reject','needs_revision','not_reviewed'),'decision')
    require(r['owner_signoff'] in ('accepted','rejected','pending'),'signoff')
    if r['reviewer_kind'] in ('independent_human','owner'):sha(r['reviewed_candidate_sha256'])
    elif r['reviewed_candidate_sha256'] is not None:sha(r['reviewed_candidate_sha256'])
    for shot in shots.values():
        ev=shot['evidence']
        if ev['state']=='decoded_reviewed' and ev['artifact_sha256']!=r['reviewed_candidate_sha256']:reasons.append('REVIEW_CANDIDATE_IDENTITY_MISMATCH')
    obs=fields(r['observations'],FLAGS)
    for k,v in obs.items():
        require(v in ('yes','no','unknown'),'qualitative status')
        if v!='yes':reasons.append('REVIEW_ITEM_UNRESOLVED:'+k)
    if r['reviewer_kind'] not in ('independent_human','owner') or r['qualitative_decision']!='accept_for_review':reasons.append('INDEPENDENT_QUALITATIVE_REVIEW_PENDING')
    if r['owner_signoff']!='accepted':reasons.append('OWNER_SIGNOFF_PENDING_OR_REJECTED')
    return {'status':'HOLD' if reasons else 'DECLARED_REFERENCE_REVIEW_COMPLETE_ONLY','input_sha256':hashlib.sha256(raw).hexdigest(),'issues':sorted(set(reasons)),'advisories':advisories,'reviewed_local_actions_declared':local_actions,'distinct_contexts_declared':len(contexts),'actual_media_opened':False,'reviewer_identity_verified':False,'evidence_hashes_independently_verified':False,'production_ready':False,'release_gate_changed':False}

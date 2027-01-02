"""Long Videos Studio v1: offline plan, explicitly fixed synthetic demonstration."""
import hashlib,json,sys,shutil,time
from pathlib import Path
from clock import validate
from checkpoint import checkpoint_plan
from audio_clock import clock_plan
from audio_fixture import run_audio_fixture
from editorial import editorial_plan
from editorial_fixture import fixture as editorial_fixture
from storyboard import review_index,render_phone_html
import media

ROOT=Path(__file__).resolve().parent
DISK_MIN=55*1024*1024
MEDIA_CAP=1_200_000
MAX_JSON=2_000_000


def _pairs(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError('duplicate JSON key')
        out[k]=v
    return out


def _load(b):
    if len(b)>MAX_JSON:raise ValueError('profile too large')
    return json.loads(b.decode('utf8'),object_pairs_hook=_pairs,parse_constant=lambda x:(_ for _ in ()).throw(ValueError('nonfinite JSON')))


def fixture_plan(source_sha,proxy_sha):
    def shot(id,a,b,t):return {'id':id,'asset':'synthetic','source_in':a,'source_out':b,'timeline_in':t,'timeline_out':t+b-a}
    rate={'num':15,'den':1}
    return {'schema':'long-episode-v1','episode_id':'synthetic-episode','fps':rate,'assets':[{'id':'synthetic','source_sha256':source_sha,'proxy_sha256':proxy_sha,'frames':1350,'fps':rate,'license':'CC0-1.0','source_provenance':'original_synthetic'}],'chapters':[{'id':'chapter-one','shots':[shot('intro',450,900,0),shot('context',0,450,450)]},{'id':'chapter-two','shots':[shot('closing',900,1350,900)]}]}


def expected_sequence(hashes,shots):
    # Only fixed fixture decode sequence, not an unbounded generic frame store.
    if len(hashes)!=media.N or len(shots)!=3:raise ValueError('fixture sequence')
    result=[]
    for s in shots:
        if s['asset']!='synthetic' or not 0<=s['source_in']<s['source_out']<=len(hashes) or s['timeline_in']!=len(result):raise ValueError('fixture clock')
        result.extend(hashes[s['source_in']:s['source_out']])
    if len(result)!=media.N:raise ValueError('fixture edited count')
    return result


def _disk(out=None,remaining=MEDIA_CAP):
    used=sum(p.stat().st_size for p in out.iterdir() if p.is_file()) if out else 0
    if used>MEDIA_CAP or shutil.disk_usage(ROOT).free<DISK_MIN+remaining:raise ValueError('disk budget HOLD; inspect existing fixture without overwriting')
    return used


def run_fixture():
    media.pins();_disk();out=ROOT/'fixture';out.mkdir(mode=0o700)
    source=out/'source.mp4';proxy=out/'proxy.mp4';edit=out/'proxy-edit.mp4';restored=out/'restored.mp4';stages={}
    def stage(name,func,*args):
        _disk(out,MEDIA_CAP-sum(p.stat().st_size for p in out.iterdir() if p.is_file()));t=time.monotonic();func(*args);stages[name]=round(time.monotonic()-t,4);_disk(out,0)
    stage('source',media.synth,source);stage('proxy',media.proxy,source,proxy)
    plan=fixture_plan(media.sha(source),media.sha(proxy));validated=validate(plan);shots=validated['shots']
    src=media.checksums(source);px=media.checksums(proxy);scaled=media.checksums(source,scaled=True)
    if px!=scaled:raise ValueError('proxy decoded identity mismatch')
    stage('proxy_edit',media.edit,proxy,edit,shots);stage('restore_original',media.edit,source,restored,shots)
    e=expected_sequence(px,shots);r=expected_sequence(src,shots)
    if media.checksums(edit)!=e or media.checksums(restored)!=r:raise ValueError('source IN/OUT decoded ordering failed')
    if media.sha(source)!=plan['assets'][0]['source_sha256'] or media.sha(proxy)!=plan['assets'][0]['proxy_sha256']:raise ValueError('source mutation')
    media.pins();files={}
    for p,size in ((source,(320,180)),(proxy,(160,90)),(edit,(160,90)),(restored,(320,180))):
        files[p.name]={'sha256':media.sha(p),'bytes':p.stat().st_size,'clock':media.frames(p,size)}
    total=sum(f['bytes'] for f in files.values());_disk(out,16384)
    result={'status':'SYNTHETIC_90S_ROUNDTRIP_VERIFIED','episode_frames':media.N,'duration_seconds':90,'files':files,'media_bytes':total,'source_unique_decoded_frames':len(set(src)),'proxy_scaled_decoded_match':True,'proxy_edit_order_exact':True,'restored_original_order_exact':True,'external_elapsed_seconds':stages,'source_and_proxy_unchanged':True,'real_episode_qualified':False,'production_ready':False,'published':False,'license':'Original synthetic fixture CC0-1.0; no audio or third-party assets.'}
    (out/'episode.json').write_text(json.dumps(plan,indent=2)+'\n');(out/'proof.json').write_text(json.dumps(result,indent=2)+'\n');return result


def repair_fixture():
    # Reuse the two exact admitted synthetic assets; no new source/proxy encode.
    source=ROOT/'admitted'/'source.mp4';proxy=ROOT/'admitted'/'proxy.mp4';media.pins()
    source_sha='de27cf415e5b531be048db87954d9af4a5d65ff9c6e11b777c6d408ee2a48a31'
    proxy_sha='4c1b6474871cc8e7db2175172aaae2ab1a33ec52f3ba50edb0b0247901fafcb1'
    if any(not p.is_file() or p.is_symlink() for p in (source,proxy)) or media.sha(source)!=source_sha or media.sha(proxy)!=proxy_sha:raise ValueError('admitted synthetic identity mismatch')
    _disk(remaining=350000);out=ROOT/'repair';out.mkdir(mode=0o700)
    plan=fixture_plan(source_sha,proxy_sha);shots=validate(plan)['shots'];src=media.checksums(source);px=media.checksums(proxy)
    if px!=media.checksums(source,scaled=True):raise ValueError('admitted proxy decoded mismatch')
    media.frames(source,(320,180));media.frames(proxy,(160,90));files={};times={}
    for name,p,size,expected in [('proxy-edit',proxy,(160,90),expected_sequence(px,shots)),('restored',source,(320,180),expected_sequence(src,shots))]:
        used=sum(f.stat().st_size for f in out.iterdir() if f.is_file());_disk(out,350000-used)
        dest=out/(name+'.mp4');t=time.monotonic();media.edit(p,dest,shots);times[name]=round(time.monotonic()-t,4)
        if sum(f.stat().st_size for f in out.iterdir() if f.is_file())>350000:raise ValueError('repair output budget HOLD')
        clock=media.frames(dest,size);actual=media.checksums(dest)
        if actual!=expected:raise ValueError('edited decoded sequence mismatch')
        files[dest.name]={'sha256':media.sha(dest),'bytes':dest.stat().st_size,'clock':clock,'decoded_equal_frames':len(actual),'decoded_sequence_sha256':hashlib.sha256(('\n'.join(actual)+'\n').encode()).hexdigest()}
    media.pins()
    if media.sha(source)!=source_sha or media.sha(proxy)!=proxy_sha:raise ValueError('admitted source mutation')
    result={'status':'SYNTHETIC_90S_CLOCK_REPAIR_VERIFIED','source_sha256':source_sha,'proxy_sha256':proxy_sha,'output_files':files,'new_media_bytes':sum(f['bytes'] for f in files.values()),'external_repair_seconds':times,'source_and_proxy_unchanged':True,'production_ready':False,'generic_laptop_qualified':False,'published':False,'license':'Original synthetic fixture CC0-1.0; no audio or third-party assets.'}
    (out/'episode.json').write_text(json.dumps(plan,indent=2)+'\n');(out/'proof.json').write_text(json.dumps(result,indent=2)+'\n');return result

def main():
    try:
        if sys.argv[1:]==['plan']:result=validate(_load(sys.stdin.buffer.read(MAX_JSON+1)))
        elif sys.argv[1:]==['checkpoint-plan']:result=checkpoint_plan(_load(sys.stdin.buffer.read(MAX_JSON+1)))
        elif sys.argv[1:]==['audio-plan']:result=clock_plan(_load(sys.stdin.buffer.read(MAX_JSON+1)))
        elif sys.argv[1:]==['storyboard-plan']:result=review_index(sys.stdin.buffer.read(MAX_JSON+1))
        elif sys.argv[1:]==['storyboard-html']:
            print(render_phone_html(sys.stdin.buffer.read(MAX_JSON+1)),end='');return 0
        elif sys.argv[1:]==['editorial-plan']:result=editorial_plan(sys.stdin.buffer.read(MAX_JSON+1))[0]
        elif sys.argv[1:]==['editorial-fixture']:result=editorial_fixture(ROOT)
        elif sys.argv[1:]==['audio-fixture']:result=run_audio_fixture(ROOT,fixture_plan('de27cf415e5b531be048db87954d9af4a5d65ff9c6e11b777c6d408ee2a48a31','4c1b6474871cc8e7db2175172aaae2ab1a33ec52f3ba50edb0b0247901fafcb1'))
        elif sys.argv[1:]==['fixture']:result=run_fixture()
        elif sys.argv[1:]==['repair-fixture']:result=repair_fixture()
        else:raise ValueError('usage: studio.py plan | checkpoint-plan | audio-plan | fixture | repair-fixture | audio-fixture | editorial-plan | editorial-fixture | storyboard-plan | storyboard-html')
        print(json.dumps(result,indent=2));return 0
    except (ValueError,TypeError,UnicodeError,RecursionError,OSError,RuntimeError) as e:
        # No source payload or local input paths echoed; preserve existing fixture.
        print(json.dumps({'status':'HOLD','reason':str(e)[:200] if isinstance(e,ValueError) else 'fixture operation failed','production_ready':False}));return 2
    except media.subprocess.SubprocessError:
        print(json.dumps({'status':'HOLD_MEDIA_OPERATION','production_ready':False}));return 2

if __name__=='__main__':raise SystemExit(main())

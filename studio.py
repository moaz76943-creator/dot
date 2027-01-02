#!/usr/bin/env python3
"""Local review-only Claude laptop front door. No automatic publishing/install."""
import argparse, hashlib, importlib.util, json, math, os, re, shutil, subprocess, sys, time
from pathlib import Path
ROOT=Path(__file__).resolve().parent
ENGINE=ROOT/'engine_snapshot'
STUDIO=ROOT/'studio'
GFX=ROOT/'graphics'
LOCK=ROOT/'SOURCE-LOCK.json'
ID=re.compile(r'^[a-zA-Z0-9_-]{3,60}$')
def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def emit(obj):print(json.dumps(obj,indent=2,ensure_ascii=False));return obj
def atomic(path,obj):
    temp=path.with_suffix('.partial.json')
    with temp.open('x') as f:json.dump(obj,f,indent=2);f.write('\n')
    temp.replace(path)
def no_symlinks(p):
    p=Path(p).absolute()
    if '..' in p.parts:raise ValueError('parent traversal not allowed')
    if any(x.is_symlink() for x in [p,*p.parents]):raise ValueError('symlink path not allowed')
    return p
def safe_existing(path,base=ROOT):
    p=no_symlinks(Path(path) if Path(path).is_absolute() else ROOT/path)
    if not p.is_relative_to(base) or not p.is_file():raise ValueError('not an allowed local input file')
    return p
def source_check():
    d=json.loads(LOCK.read_text())
    seen=set()
    for row in d['source_files']:
        p=safe_existing(row['path'])
        if row['path'] in seen or sha(p)!=row['sha256']:raise ValueError('source pin mismatch: '+row['path'])
        seen.add(row['path'])
    return len(seen)
def version(cmd):
    try:return subprocess.check_output(cmd,text=True,stderr=subprocess.STDOUT,timeout=10).splitlines()[0].strip()
    except (OSError,subprocess.SubprocessError):return None
def env_for(args):
    env=dict(os.environ);env.update(PYTHONPATH=str(ENGINE)+((':'+str(args.deps)) if args.deps else ''),PYTHONDONTWRITEBYTECODE='1',
                                  HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1',GIVEMOTION_NO_SKILL_NOTE='1')
    # No tokens or keys are passed into the renderer. Project-local tools only.
    allow={'PATH','HOME','LANG','LC_ALL','TZ','TMPDIR','DISPLAY','XDG_RUNTIME_DIR','PYTHONPATH','PYTHONDONTWRITEBYTECODE','HF_HUB_OFFLINE','TRANSFORMERS_OFFLINE','HF_HUB_DISABLE_TELEMETRY','GIVEMOTION_NO_SKILL_NOTE'}
    return {k:v for k,v in env.items() if k in allow}
def runtime_verify(args):
    if not args.runtime_dir:raise ValueError('explicit verified --runtime-dir required, no download')
    cache=no_symlinks(args.runtime_dir);rows=[]
    for line in (ENGINE/'tools/renderer-runtime/sha256sums.txt').read_text().splitlines():
        h,n=line.split();p=no_symlinks(cache/n)
        if not p.is_file() or sha(p)!=h:raise ValueError('runtime pin missing/mismatch: '+n)
        rows.append(n)
    if not os.access(cache/'chromium',os.X_OK):raise ValueError('Chromium not executable')
    return cache,rows
def doctor(args):
    blocked=[];n=source_check()
    node=version(['node','--version']);ff=version(['ffmpeg','-version']);probe=version(['ffprobe','-version'])
    if node!='v24.24.0':blocked.append('Node pinned v24.24.0 unavailable/drift')
    if not ff or not ff.startswith('ffmpeg version 7.1.6-0+deb13u1'):blocked.append('FFmpeg pinned 7.1.6-0+deb13u1 unavailable/drift')
    if not probe or not probe.startswith('ffprobe version 7.1.6-0+deb13u1'):blocked.append('ffprobe pinned 7.1.6-0+deb13u1 unavailable/drift')
    try:cache,runtime=runtime_verify(args)
    except (ValueError,OSError) as e:runtime=[];blocked.append(str(e))
    return {'source_files_verified':n,'node':node,'ffmpeg':ff,'ffprobe':probe,'runtime_files_verified':runtime,
            'visual_preflight_ready':not blocked,'blocking':blocked,'release_ready':False,
            'release_blockers':['local runtime/audio/model/ASR/full visual/rights/owner review not certified by doctor','no measured independent vision or publication rights'],
            'scope':'Visual prerequisites only. No executable renderer started, no package install.'}
def load_json(path):
    data=path.read_bytes()
    if len(data)>512*1024:raise ValueError('JSON exceeds bound')
    def pairs(seq):
        out={}
        for k,v in seq:
            if k in out:raise ValueError('duplicate JSON key')
            out[k]=v
        return out
    def bad(_):raise ValueError('nonfinite JSON')
    return json.loads(data,object_pairs_hook=pairs,parse_constant=bad)
def original_recipe():
    p=ENGINE/'original_recipe_studio.py';spec=importlib.util.spec_from_file_location('dot_recipe_source',p)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.ROOT=ROOT
    return m
def recipe_plan(path):
    source_check();d=load_json(safe_existing(path,STUDIO/'projects'))
    if not isinstance(d,dict) or not isinstance(d.get('assets'),dict) or not isinstance(d.get('beats'),list):raise ValueError('invalid recipe shape')
    if not 1<=len(d['assets'])<=40:raise ValueError('asset count bound')
    duration=d.get('duration')
    if type(duration) not in (int,float) or not math.isfinite(duration) or not 25<=duration<=30 or abs(duration*30-round(duration*30))>1e-8:raise ValueError('current cultural plan requires native 25–30s at 30fps')
    if not isinstance(d.get('source'),str) or not d['source'].startswith('https://'):raise ValueError('claim source required')
    for a in d['assets'].values():
        if not isinstance(a,dict) or not isinstance(a.get('path'),str):raise ValueError('invalid asset')
        if Path(a['path']).is_absolute():raise ValueError('asset path must be relative to repository')
        p=safe_existing(a['path'],STUDIO)
        if not p.is_relative_to(STUDIO/'assets') and not p.is_relative_to(STUDIO/'projects'):raise ValueError('asset must be in studio/assets or studio/projects')
        if p.stat().st_size>20*1024*1024:raise ValueError('asset exceeds bound')
    compiled=original_recipe().validate(d)
    return d,compiled
def claim_job(job):
    if not ID.fullmatch(job):raise ValueError('invalid job id')
    p=no_symlinks(STUDIO/'jobs'/job);p.mkdir(exist_ok=False);return p
def stage_demo(job):
    stage=job/'render-input';stage.mkdir()
    for rel in ('core/src/studio.mjs','core/src/timing.mjs','vendor/sources/three/build/three.module.js','vendor/sources/three/build/three.core.js','vendor/sources/three/LICENSE'):
        dest=stage/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(safe_existing('graphics/'+rel),dest)
    if sha(ROOT/'fixtures/demo.html')!='cd4669e0b00eb6b764f0f151076127105a8b1dc026b3d6f6ac3991275748ea20':raise ValueError('demo source changed')
    shutil.copyfile(ROOT/'fixtures/demo.html',stage/'index.html')
    (stage/'givemotion.json').write_text('{}\n')
    return stage
def stage_recipe(job,d,compiled):
    stage=job/'render-input';stage.mkdir()
    for a in d['assets'].values():
        p=safe_existing(a['path'],STUDIO);dest=stage/a['path'];dest.parent.mkdir(parents=True,exist_ok=True)
        if not dest.exists():shutil.copyfile(p,dest)
        if sha(dest)!=a['sha256']:raise ValueError('staged asset changed')
    html=(ENGINE/'scripts/motion_library.html').read_text().replace('__DURATION__',str(d['duration'])).replace('__RECIPE__',json.dumps(compiled,ensure_ascii=True).replace('</','<\\/'))
    (stage/'index.html').write_text(html);(stage/'givemotion.json').write_text('{}\n')
    return stage
def command(cmd,log,env,timeout=300):
    started=time.monotonic()
    with log.open('xb') as f:
        p=subprocess.run([str(x) for x in cmd],stdout=f,stderr=subprocess.STDOUT,cwd=log.parent,env=env,timeout=timeout)
    return p.returncode,round(time.monotonic()-started,3)
def raw_probe(path):
    x=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_entries','stream=codec_name,codec_type,width,height,pix_fmt,r_frame_rate,avg_frame_rate,nb_read_frames:format=duration','-of','json',str(path)],text=True,timeout=40))
    return x
def run_visual(args,job,stage,full=False,expected_frames=60):
    env=env_for(args);cache,_=runtime_verify(args)
    env.update(DOT_CHROMIUM_CACHE=str(cache),GIVEMOTION_CACHE=str(job/'cache'),GIVEMOTION_NO_GPU='1')
    # Runtime wrapper has a restore path only if cache verification fails. We provide an already verified cache
    # and a nonexistent archive in this isolated job, so it cannot download or restore if verification changes.
    env['DOT_CHROMIUM_ARCHIVE']=str(job/'no-archive-bundled')
    video=job/'raw.mp4';runner=ENGINE/'tools/renderer-runtime/run.sh';cli=ENGINE/'tools/givemotion/package/src/cli.js'
    cmd=[runner,'node',cli,'render',stage/'index.html','-o',video,'--fps','30','--scale','1' if full else '0.5','--quality','high','--workers','1','--capture','beginframe','--muted','--no-cache']
    if not full:cmd+=['--frames','0-60']
    code,elapsed=command(cmd,job/'render.log',env,timeout=1800 if full else 180)
    if code or not video.is_file():raise ValueError('renderer failed; see job render.log; do not auto-retry')
    probe=raw_probe(video);streams=probe['streams'];size=(1080,1920) if full else (540,960)
    v=streams[0] if len(streams)==1 else {}
    actual=(v.get('width'),v.get('height'))==size and v.get('codec_name')=='h264' and v.get('pix_fmt')=='yuv420p' and v.get('r_frame_rate')=='30/1' and v.get('avg_frame_rate')=='30/1' and v.get('nb_read_frames')==str(expected_frames) and v.get('codec_type')=='video'
    if not actual:raise ValueError('decoded raw media specification mismatch')
    qa_code,qa_elapsed=command([sys.executable,ENGINE/'qa/preview_gate.py',video,'--report',job/'visual-qa.json','--required-fps','30'],job/'qa.log',env,timeout=180)
    q=load_json(job/'visual-qa.json') if (job/'visual-qa.json').is_file() else {'pass':False,'error':'QA did not return report'}
    return {'status':'REVIEW_ONLY_HOLD','raw_verified':True,'frames':expected_frames,'size':list(size),'fps':30,'silent':True,'raw_sha256':sha(video),'raw_bytes':video.stat().st_size,'elapsed_seconds':elapsed,
            'qa_elapsed_seconds':qa_elapsed,'qa_exit':qa_code,'qa':q,'release_ready':False,'publish':False,'scope':'Raw local preflight; actual audio/rights/creative/independent review not passed'}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--runtime-dir',type=Path);p.add_argument('--deps',type=Path)
    s=p.add_subparsers(dest='command',required=True);s.add_parser('doctor')
    a=s.add_parser('plan');a.add_argument('recipe')
    a=s.add_parser('demo');a.add_argument('--job',required=True)
    a=s.add_parser('preview');a.add_argument('recipe');a.add_argument('--job',required=True);a.add_argument('--full',action='store_true')
    args=p.parse_args()
    if args.command=='doctor':r=emit(doctor(args));return 0 if r['visual_preflight_ready'] else 2
    if args.command=='plan':d,c=recipe_plan(args.recipe);emit({'status':'PLAN_STRUCTURAL_PASS','id':d['id'],'beats':len(c['beats']),'release_ready':False});return 0
    r=doctor(args)
    if not r['visual_preflight_ready']:emit(r);return 2
    d=c=None
    if args.command=='preview':d,c=recipe_plan(args.recipe)
    job=claim_job(args.job)
    try:
        stage=stage_demo(job) if args.command=='demo' else stage_recipe(job,d,c)
        full=(args.command=='preview' and args.full);expected=round(d['duration']*30) if full else 60
        result=run_visual(args,job,stage,full,expected)
    except (ValueError,OSError,subprocess.SubprocessError) as e:
        atomic(job/'receipt.json',{'status':'HOLD','reason':str(e),'publish':False});raise
    atomic(job/'receipt.json',result);emit(result);return 0 if result['raw_verified'] and (not full or result['qa'].get('pass') is True) else 2
if __name__=='__main__':
    try:raise SystemExit(main())
    except (ValueError,OSError,TypeError,KeyError,subprocess.SubprocessError) as e:print('HOLD:',str(e),file=sys.stderr);raise SystemExit(2)

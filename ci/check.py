"""Fixed stdlib toolkit synthetic runner. No package install or deployment."""
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys

ROOT=Path(__file__).resolve().parent.parent
GROUPS=(('core','test_advisor.py',21),('core','test_asset_budget.py',11),('localization','test_localization_audit.py',20),('dependency','test_dependency_audit.py',23),('accessibility','test_accessibility_audit.py',24),('handoff','test_handoff_audit.py',20),('http_contract','test_http_contract.py',25),('ci','test_check.py',8))
LINE=re.compile(r'([0-9a-f]{64})  \./([A-Za-z0-9._/-]+)\Z')


def snapshot(root):
    root=Path(root)
    if not root.is_dir() or root.is_symlink():raise ValueError('invalid root')
    manifest=root/'MANIFEST.sha256'
    if not manifest.is_file() or manifest.is_symlink() or manifest.stat().st_size>128_000:raise ValueError('invalid manifest')
    expected={}
    for line in manifest.read_text(encoding='ascii').splitlines():
        m=LINE.fullmatch(line)
        if not m:raise ValueError('invalid manifest row')
        h,n=m.groups();p=Path(n)
        if p.is_absolute() or str(p)!=n or any(x in {'.','..','.git','__pycache__'} for x in p.parts) or n=='MANIFEST.sha256' or n in expected:raise ValueError('invalid manifest path')
        expected[n]=h
    if not expected or len(expected)>2048:raise ValueError('manifest count')
    actual={};total=0
    for folder,dirs,files in os.walk(root,followlinks=False):
        for d in list(dirs):
            p=Path(folder)/d
            if p==root/'.git':dirs.remove(d);continue
            if p.is_symlink():raise ValueError('linked directory')
        for f in files:
            p=Path(folder)/f;n=p.relative_to(root).as_posix()
            if n=='.git':raise ValueError('git worktree indirection unsupported; use full checkout')
            if p.is_symlink() or not stat.S_ISREG(p.stat().st_mode):raise ValueError('nonregular source')
            if n=='MANIFEST.sha256':continue
            size=p.stat().st_size;total+=size
            if size>4_000_000 or total>16_000_000 or len(actual)>=2048:raise ValueError('bounded snapshot size')
            actual[n]=hashlib.sha256(p.read_bytes()).hexdigest()
    if actual!=expected:raise ValueError('source inventory mismatch')
    return hashlib.sha256(manifest.read_bytes()).hexdigest(),actual


def run(root=ROOT):
    first=snapshot(root);results=[]
    # Explicit filenames only; no loading arbitrary group names from manifests.
    for folder,file,count in GROUPS:
        path=root/folder/file
        if str(path.relative_to(root)) not in first[1]:raise ValueError('missing fixed test file')
        r=subprocess.run([sys.executable,'-I','-B','-m','unittest','discover','-s','.', '-p',file,'-v'],cwd=root/folder,env={'PATH':os.defpath,'PYTHONDONTWRITEBYTECODE':'1'},capture_output=True,text=True,timeout=30,check=False)
        sys.stdout.write(r.stdout);sys.stderr.write(r.stderr)
        observed=re.findall(r'^Ran (\d+) tests? in ',r.stderr,re.M)
        ok=r.returncode==0 and observed==[str(count)] and re.search(r'^OK$',r.stderr,re.M) is not None
        results.append({'group':folder+'/'+file,'expected_tests':count,'observed_tests':int(observed[0]) if len(observed)==1 else None,'pass':ok})
    if snapshot(root)!=first:raise ValueError('source inventory changed during tests')
    return {'status':'PASS_SYNTHETIC' if all(r['pass'] for r in results) else 'HOLD','source_manifest_sha256':first[0],'manifest_members':len(first[1]),'groups':results,'production_ready':False,'github_execution_verified':False}


def main():
    try:r=run();print(json.dumps(r,indent=2));return 0 if r['status']=='PASS_SYNTHETIC' else 1
    except (OSError,ValueError,subprocess.TimeoutExpired):print(json.dumps({'status':'HOLD_SOURCE_OR_TEST_PREFLIGHT','production_ready':False}));return 1

if __name__=='__main__':raise SystemExit(main())

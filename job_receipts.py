"""Local immutable visual-job identity and Linux one-render lane. No subprocesses."""
import contextlib
import ctypes
import sys
try:
    import fcntl
except ImportError:
    fcntl=None
import hashlib
import json
import os
import stat
from pathlib import Path

SCHEMA='dot-local-visual-receipt-v2'
ARTIFACTS=('raw.mp4','visual-qa.json','render.log','qa.log','input-receipt.json')

def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def digest(path):
    path=Path(path)
    if path.is_symlink() or not path.is_file():raise ValueError('missing or linked file: '+path.name)
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()
def hash_object(value):return hashlib.sha256(canonical(value)).hexdigest()

def tree_identity(root,max_files=20000,max_bytes=350*1024*1024):
    root=Path(root)
    if root.is_symlink() or not root.is_dir():raise ValueError('invalid tree root')
    entries=[];total=0
    for current,dirs,files in os.walk(root,followlinks=False):
        for n in sorted(dirs+files):
            p=Path(current)/n
            if p.is_symlink():raise ValueError('linked input tree member')
            if p.is_dir():continue
            if not p.is_file():raise ValueError('nonregular tree member')
            size=p.stat().st_size;total+=size
            if total>max_bytes or len(entries)>=max_files:raise ValueError('input tree exceeds bound')
            entries.append({'path':p.relative_to(root).as_posix(),'size':size,'sha256':digest(p)})
    entries.sort(key=lambda row:row['path'])
    return {'count':len(entries),'bytes':total,'sha256':hash_object(entries)}

def dependency_identity(path):
    if path is None:return {'qualified':False,'reason':'explicit trusted local QA dependencies not provided'}
    root=Path(path)
    if root.is_symlink() or not root.is_dir():raise ValueError('invalid explicit dependency directory')
    names=['numpy','scipy'];rows={}
    for n in names:
        rows[n]=tree_identity(root/n)
        for extra in sorted(root.glob(n+'-*.dist-info'))+([root/(n+'.libs')] if (root/(n+'.libs')).exists() else []):
            rows[extra.name]=tree_identity(extra)
    if not all(any(k.startswith(n+'-') and k.endswith('.dist-info') for k in rows) for n in names):
        raise ValueError('dependency metadata unavailable')
    return {'qualified':True,'sha256':hash_object(rows),'files':sum(v['count'] for v in rows.values()),
            'bytes':sum(v['bytes'] for v in rows.values())}

def _identity_file(path):
    p=Path(path)
    return {'sha256':digest(p),'bytes':p.stat().st_size}
def artifact_identity(job):
    return {n:_identity_file(Path(job)/n) for n in ARTIFACTS}

def verify_result_shape(result,fingerprint):
    inputs=fingerprint['inputs']
    if result.get('frames')!=inputs['frames'] or result.get('size')!=inputs['size'] or result.get('fps')!=inputs['fps'] or result.get('silent') is not True:
        raise ValueError('RESULT_PLAN_MISMATCH')
    qa=result.get('qa')
    if not isinstance(qa,dict) or type(qa.get('pass')) is not bool or (result.get('qa_exit')==0)!=qa['pass']:
        raise ValueError('QA_STATUS_MISMATCH')

def verify_input_receipt(job,fp,stage):
    expected={'schema':SCHEMA,'status':'IN_PROGRESS','fingerprint':fp,'fingerprint_sha256':hash_object(fp),'render_input':stage,'publish':False}
    if json.loads((Path(job)/'input-receipt.json').read_text())!=expected:raise ValueError('INPUT_RECEIPT_MISMATCH')

def seal(job,result,fingerprint,stage_identity):
    if result.get('raw_verified') is not True or result.get('release_ready') is not False or result.get('publish') is not False:
        raise ValueError('unverified result cannot be sealed')
    if result.get('status')!='REVIEW_ONLY_HOLD':raise ValueError('unexpected status')
    verify_result_shape(result,fingerprint)
    artifacts=artifact_identity(job)
    verify_input_receipt(job,fingerprint,stage_identity)
    if artifacts['raw.mp4']['sha256']!=result.get('raw_sha256') or artifacts['raw.mp4']['bytes']!=result.get('raw_bytes'):
        raise ValueError('raw output changed before seal')
    qa=json.loads((Path(job)/'visual-qa.json').read_text())
    if qa!=result.get('qa'):raise ValueError('QA evidence changed before seal')
    return {**result,'schema':SCHEMA,'fingerprint':fingerprint,'fingerprint_sha256':hash_object(fingerprint),
            'render_input':stage_identity,'artifacts':artifacts}

def recover(job,receipt,expected,current_stage):
    if receipt.get('schema')!=SCHEMA:raise ValueError('LEGACY_OR_PARTIAL_RECEIPT_HOLD')
    if receipt.get('status')!='REVIEW_ONLY_HOLD' or receipt.get('raw_verified') is not True or receipt.get('release_ready') is not False or receipt.get('publish') is not False:
        raise ValueError('RECEIPT_STATUS_HOLD')
    if expected.get('deps',{}).get('qualified') is not True:raise ValueError('DEPENDENCY_IDENTITY_HOLD')
    if receipt.get('fingerprint')!=expected or receipt.get('fingerprint_sha256')!=hash_object(expected):
        raise ValueError('PLAN_OR_RUNTIME_FINGERPRINT_MISMATCH')
    if receipt.get('render_input')!=current_stage:raise ValueError('STAGED_INPUT_MISMATCH')
    verify_result_shape(receipt,expected)
    actual=artifact_identity(job)
    verify_input_receipt(job,expected,current_stage)
    if receipt.get('artifacts')!=actual or actual['raw.mp4']['sha256']!=receipt.get('raw_sha256') or actual['raw.mp4']['bytes']!=receipt.get('raw_bytes'):
        raise ValueError('ARTIFACT_MISMATCH')
    if json.loads((Path(job)/'visual-qa.json').read_text())!=receipt.get('qa'):raise ValueError('QA_RECEIPT_MISMATCH')
    return {'status':'CACHED_REVIEW_ONLY_HOLD','reused':True,'rendered_again':False,'raw_sha256':receipt['raw_sha256'],
            'raw_bytes':receipt['raw_bytes'],'frames':receipt['frames'],'qa':receipt['qa'],'qa_exit':receipt['qa_exit'],
            'release_ready':False,'publish':False,'scope':'Exact local cache identity; not fresh decoded QA or creative approval.'}

def require_linux():
    if sys.platform!='linux' or fcntl is None:raise ValueError('Linux render-lane support required; use validated Linux environment')

class ProcessWitness:
    """For one dedicated wrapper process: adopt detached descendants before launching."""
    def __init__(self):
        self.safe_to_release=True
        self.enabled=False
    def begin(self):
        if not self.enabled:
            require_linux()
            # Linux PR_SET_CHILD_SUBREAPER=36. Adopt orphaned detached Chromium descendants.
            libc=ctypes.CDLL(None,use_errno=True)
            if libc.prctl(36,1,0,0,0)!=0:raise ValueError('child ownership witness unavailable before launch')
            self.enabled=True
        if not self.safe_to_release:raise ValueError('previous subprocess completion uncertain')
        if not self._idle():
            self.safe_to_release=False
            raise ValueError('existing child process; render lane HOLD')
        self.safe_to_release=False
    @staticmethod
    def _idle():
        # Only our own direct/adopted descendants, not arbitrary other system processes.
        # Reap exited descendants; a living descendant means no proof of idle.
        while True:
            try:pid,_=os.waitpid(-1,os.WNOHANG)
            except ChildProcessError:return True
            if pid==0:return False
    def completed(self,returncode):
        if type(returncode) is not int or returncode<0:raise ValueError('subprocess interrupted; child state HOLD')
        if not self._idle():raise ValueError('detached descendant remains; render lane HOLD')
        self.safe_to_release=True
    def launch_failed(self):
        # Popen raised an OSError before successful exec; only release with no child.
        if self._idle():self.safe_to_release=True

@contextlib.contextmanager
def lane(jobs):
    """Exclusive cooperating process lock. Do not unlink permanent lock file."""
    require_linux()
    jobs=Path(jobs)
    if jobs.is_symlink() or not jobs.is_dir():raise ValueError('invalid jobs directory')
    lock=jobs/'.render-lane.lock';marker=jobs/'.render-lane.active'
    fd=os.open(lock,os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
    try:
        st=os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1:raise ValueError('invalid lane lock inode')
        try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError as e:raise ValueError('RENDER_LANE_BUSY_HOLD') from e
        now=lock.lstat()
        if now.st_ino!=st.st_ino or now.st_dev!=st.st_dev:raise ValueError('LANE_LOCK_REPLACED_HOLD')
        if marker.exists() or marker.is_symlink():raise ValueError('STALE_OR_ACTIVE_LANE_MARKER_HOLD')
        yield marker
    finally:
        os.close(fd)

def start_marker(marker,job_id):
    fd=os.open(marker,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
    with os.fdopen(fd,'w') as f:
        json.dump({'job':job_id,'status':'IN_PROGRESS'},f);f.write('\n');f.flush();os.fsync(f.fileno())

def complete_marker(marker,job_id):
    if Path(marker).is_symlink() or json.loads(Path(marker).read_text())!={'job':job_id,'status':'IN_PROGRESS'}:
        raise ValueError('LANE_MARKER_CHANGED_HOLD')
    Path(marker).unlink()

def lane_status(jobs):
    """Read-only moving snapshot; no marker creation, removal, or process execution."""
    require_linux()
    jobs=Path(jobs)
    if jobs.is_symlink() or not jobs.is_dir():raise ValueError('invalid jobs directory')
    lock=jobs/'.render-lane.lock';marker=jobs/'.render-lane.active'
    active=False
    if lock.exists() or lock.is_symlink():
        fd=os.open(lock,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
        try:
            st=os.fstat(fd)
            if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1:raise ValueError('invalid lane lock inode')
            try:fcntl.flock(fd,fcntl.LOCK_SH|fcntl.LOCK_NB)
            except BlockingIOError:active=True
            now=lock.lstat()
            if now.st_ino!=st.st_ino or now.st_dev!=st.st_dev:raise ValueError('lane lock replaced')
            if not active:return _marker_status(marker,False)
        finally:os.close(fd)
    return _marker_status(marker,active)

def _marker_status(marker,active):
    status='ACTIVE_LOCK_HOLD' if active else 'IDLE_SNAPSHOT'
    job=None
    if marker.exists() or marker.is_symlink():
        if marker.is_symlink() or not marker.is_file() or marker.stat().st_size>4096:raise ValueError('invalid lane marker')
        value=json.loads(marker.read_text())
        if set(value)!={'job','status'} or value['status']!='IN_PROGRESS' or type(value['job']) is not str:raise ValueError('invalid lane marker')
        job=value['job']
        if not active:status='UNCERTAIN_MARKER_HOLD'
    return {'status':status,'job':job,'scope':'Read-only snapshot; no recovery authorization or proof of system process emptiness.'}

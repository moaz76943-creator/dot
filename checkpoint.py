"""Explicit segment identities and private scratch restart ledger (no renderer)."""
import hashlib,json,os,re,stat,tempfile,uuid
from pathlib import Path
from clock import validate,digest,ident,fps,count,LICENSE

MAX_ARTIFACT=4_000_000
ID=re.compile(r'[0-9a-f]{64}\Z')
TOKEN=re.compile(r'[a-f0-9]{32}\Z')

def _canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
def _sha(b):return hashlib.sha256(b).hexdigest()

def checkpoint_plan(profile):
    if type(profile) is not dict or set(profile)!={'schema','episode','runtime_sha256','encoder_sha256'} or profile['schema']!='checkpoint-plan-v1':raise ValueError('checkpoint profile')
    episode=profile['episode'];p=validate(episode);runtime=digest(profile['runtime_sha256']);encoder=digest(profile['encoder_sha256'])
    assets={a['id']:a for a in episode['assets']};timeline_digest=_sha(_canonical(p));jobs=[]
    for s in p['shots']:
        a=assets[s['asset']]
        identity={'schema':'segment-job-v1','episode_id':p['episode_id'],'timeline_sha256':timeline_digest,'shot':s,'fps':p['fps'],'source_sha256':a['source_sha256'],'proxy_sha256':a['proxy_sha256'],'source_frames':a['frames'],'license':a['license'],'provenance':a['source_provenance'],'runtime_sha256':runtime,'encoder_sha256':encoder}
        jobs.append({'key':_sha(_canonical(identity)),'identity':identity})
    return {'schema':'checkpoint-jobs-v1','jobs':jobs,'timeline_sha256':timeline_digest,'declared_plan_only':True,'source_runtime_verified':False,'production_ready':False}

def _check_job(job):
    if type(job) is not dict or set(job)!={'key','identity'} or type(job['key']) is not str or not ID.fullmatch(job['key']) or type(job['identity']) is not dict or _sha(_canonical(job['identity']))!=job['key']:raise ValueError('identity mismatch')
    i=job['identity'];fields={'schema','episode_id','timeline_sha256','shot','fps','source_sha256','proxy_sha256','source_frames','license','provenance','runtime_sha256','encoder_sha256'}
    if set(i)!=fields or i['schema']!='segment-job-v1':raise ValueError('job schema')
    for k in ('timeline_sha256','source_sha256','proxy_sha256','runtime_sha256','encoder_sha256'):digest(i[k])
    ident(i['episode_id']);rate=fps(i['fps']);count(i['source_frames'],1)
    if rate<1 or rate>120 or i['license'] not in LICENSE or i['provenance'] not in ('original_synthetic','user_authorized','declared_external'):raise ValueError('job provenance/clock')
    s=i['shot']; required={'id','asset','source_in','source_out','timeline_in','timeline_out','chapter'}
    if type(s) is not dict or set(s)!=required or any(type(s[k]) is not int for k in ('source_in','source_out','timeline_in','timeline_out')) or not 0<=s['source_in']<s['source_out']<=i['source_frames'] or s['timeline_in']<0 or s['timeline_out']-s['timeline_in']!=s['source_out']-s['source_in']:raise ValueError('job interval')
    for k in ('id','asset','chapter'):ident(s[k])
    return i,s['source_out']-s['source_in']

def _directory(fd,name):return os.open(name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=fd)
def _read(fd,name,limit):
    n=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=fd)
    with os.fdopen(n,'rb') as f:
        info=os.fstat(f.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size>limit or info.st_nlink!=1:raise ValueError('not bounded regular artifact')
        data=f.read(limit+1)
        if len(data)>limit:raise ValueError('artifact limit')
        return data

def _write(fd,name,data):
    n=os.open(name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600,dir_fd=fd)
    with os.fdopen(n,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())

def _exists(fd,name):
    try:os.stat(name,dir_fd=fd,follow_symlinks=False);return True
    except FileNotFoundError:return False

class Ledger:
    """POSIX atomic fixture ledger for trusted single-host callers, not distributed locking.

    Caller-supplied TemporaryDirectory object only; no arbitrary project path.
    Acknowledging interrupted owner is explicit; never infer process death from age.
    Completed bytes require independently verified decoded receipt from trusted caller.
    This ledger checks byte identity and matching declarations, not media validity.
    """
    def __init__(self,fixture):
        if type(fixture) is not tempfile.TemporaryDirectory:raise ValueError('scratch fixture object required')
        required=(os.open,os.mkdir,os.rename,os.unlink,os.stat)
        if not hasattr(os,'O_NOFOLLOW') or not hasattr(os,'O_DIRECTORY') or not all(x in os.supports_dir_fd for x in required):raise ValueError('safe POSIX ledger unavailable')
        p=Path(fixture.name)
        if p.parent.resolve()!=Path(tempfile.gettempdir()).resolve() or p.resolve()!=p.absolute() or p.is_symlink():raise ValueError('isolated scratch fixture required')
        self.fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
        s=os.fstat(self.fd)
        if stat.S_IMODE(s.st_mode)!=0o700 or (hasattr(os,'getuid') and s.st_uid!=os.getuid()):self.close();raise ValueError('private scratch required')
    def close(self):
        if self.fd is not None:os.close(self.fd);self.fd=None
    def __enter__(self):return self
    def __exit__(self,*_):self.close()
    def _jobfd(self,job,create=False):
        _check_job(job);key=job['key']
        if create:
            try:os.mkdir(key,0o700,dir_fd=self.fd)
            except FileExistsError:pass
        return _directory(self.fd,key)
    def _done(self,fd,job):
        i,n=_check_job(job)
        if not _exists(fd,'done'):return None
        d=_directory(fd,'done')
        try:
            if sorted(os.listdir(d))!=['artifact.bin','receipt.json']:raise ValueError('done inventory mismatch')
            raw=_read(d,'receipt.json',65536);r=json.loads(raw);a=_read(d,'artifact.bin',MAX_ARTIFACT)
            if _canonical(r)!=raw:raise ValueError('receipt not canonical')
            fields={'job_key','identity','artifact_sha256','artifact_bytes','decoded_frames','source_clock_sha256','decoded_sequence_sha256'}
            if type(r) is not dict or set(r)!=fields or r['job_key']!=job['key'] or r['identity']!=i or r['artifact_sha256']!=_sha(a) or r['artifact_bytes']!=len(a) or r['decoded_frames']!=n:raise ValueError('committed receipt mismatch')
            digest(r['source_clock_sha256']);digest(r['decoded_sequence_sha256']);return r
        finally:os.close(d)
    def inspect(self,job):
        try:fd=self._jobfd(job)
        except FileNotFoundError:return {'state':'MISSING'}
        except (OSError,ValueError):return {'state':'HOLD_INVALID'}
        try:
            r=self._done(fd,job)
            if r is not None:return {'state':'REUSABLE_BYTE_IDENTITY_ONLY','receipt':r,'media_independently_verified':False}
            if _exists(fd,'claim.json'):return {'state':'CLAIMED_OR_INTERRUPTED_HOLD'}
            if any(n.startswith('pending-') for n in os.listdir(fd)):return {'state':'INTERRUPTED_NO_COMMIT_HOLD'}
            return {'state':'MISSING'}
        except (OSError,ValueError,TypeError):return {'state':'HOLD_INVALID'}
        finally:os.close(fd)
    def claim(self,job):
        fd=self._jobfd(job,True)
        try:
            if self._done(fd,job) is not None:return {'state':'REUSABLE_BYTE_IDENTITY_ONLY'}
            if any(n.startswith('pending-') for n in os.listdir(fd)):return {'state':'INTERRUPTED_NO_COMMIT_HOLD'}
            token=uuid.uuid4().hex
            try:_write(fd,'claim.json',_canonical({'job_key':job['key'],'token':token}))
            except FileExistsError:return {'state':'CLAIM_CONFLICT_HOLD'}
            os.fsync(fd)
            # A prior owner may have committed between the initial check and
            # our exclusive acquisition. Recheck while holding our new claim.
            if self._done(fd,job) is not None:
                self._owner(fd,job,token);os.unlink('claim.json',dir_fd=fd);os.fsync(fd)
                return {'state':'REUSABLE_BYTE_IDENTITY_ONLY'}
            return {'state':'CLAIMED','token':token}
        finally:os.close(fd)
    def _owner(self,fd,job,token):
        if type(token) is not str or not TOKEN.fullmatch(token):raise ValueError('claim token')
        d=json.loads(_read(fd,'claim.json',4096))
        if d!={'job_key':job['key'],'token':token}:raise ValueError('claim owner mismatch')
    def commit(self,job,token,artifact,receipt):
        identity,n=_check_job(job)
        if type(artifact) is not bytes or not 0<len(artifact)<=MAX_ARTIFACT or type(receipt) is not dict or set(receipt)!={'decoded_frames','source_clock_sha256','decoded_sequence_sha256'} or type(receipt['decoded_frames']) is not int or receipt['decoded_frames']!=n:raise ValueError('bounded artifact/receipt')
        digest(receipt['source_clock_sha256']);digest(receipt['decoded_sequence_sha256']);fd=self._jobfd(job)
        try:
            self._owner(fd,job,token)
            if _exists(fd,'done'):raise ValueError('completed segment immutable')
            pending='pending-'+token;os.mkdir(pending,0o700,dir_fd=fd);p=_directory(fd,pending)
            try:
                r={'job_key':job['key'],'identity':identity,'artifact_sha256':_sha(artifact),'artifact_bytes':len(artifact),**receipt}
                _write(p,'artifact.bin',artifact);_write(p,'receipt.json',_canonical(r));os.fsync(p)
            finally:os.close(p)
            # Exclusive claim + same-filesystem atomic rename. No existing done allowed.
            if _exists(fd,'done'):raise ValueError('completed segment immutable')
            os.rename(pending,'done',src_dir_fd=fd,dst_dir_fd=fd);os.fsync(fd);os.unlink('claim.json',dir_fd=fd);os.fsync(fd)
            return self._done(fd,job)
        finally:os.close(fd)
    def acknowledge_stopped(self,job,token,*,owner_confirmed_stopped=False):
        if owner_confirmed_stopped is not True:raise ValueError('explicit stopped owner confirmation required')
        fd=self._jobfd(job)
        try:
            self._owner(fd,job,token)
            if _exists(fd,'done'):raise ValueError('completed segment immutable')
            pending='pending-'+token
            if _exists(fd,pending):
                pfd=_directory(fd,pending);os.close(pfd)
                if _exists(fd,'abandoned-'+token):raise ValueError('existing failure evidence')
                os.rename(pending,'abandoned-'+token,src_dir_fd=fd,dst_dir_fd=fd)
            if _exists(fd,'failed-'+token+'.json'):raise ValueError('existing failure evidence')
            os.rename('claim.json','failed-'+token+'.json',src_dir_fd=fd,dst_dir_fd=fd);os.fsync(fd)
            return {'state':'STOPPED_ACKNOWLEDGED_NEW_CLAIM_ALLOWED','old_evidence_preserved':True}
        finally:os.close(fd)

"""Small explicit-inventory archive verifier and isolated scratch fixture restore."""
from __future__ import annotations
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import struct
import tempfile
import zipfile

MAX_ZIP=2_000_000
MAX_MEMBERS=128
MAX_FILE=512_000
MAX_TOTAL=1_000_000
MANIFEST='MANIFEST.json'
SAFE=re.compile(r'[A-Za-z0-9._/-]{1,160}\Z')


def _path(v):
    if not isinstance(v,str) or not SAFE.fullmatch(v):raise ValueError('unsafe member path')
    p=PurePosixPath(v)
    if p.is_absolute() or str(p)!=v or not p.parts or len(p.parts)>8 or any(x in {'.','..'} or x.startswith('.') or x.endswith('.') for x in p.parts):raise ValueError('unsafe/noncanonical path')
    for part in p.parts:
        if part.split('.')[0].casefold() in {'con','prn','aux','nul',*(f'com{i}' for i in range(1,10)),*(f'lpt{i}' for i in range(1,10))}:raise ValueError('reserved path component')
    if v.casefold()==MANIFEST.casefold():raise ValueError('reserved manifest path')
    return v


def _sha(b):return hashlib.sha256(b).hexdigest()


def _inventory(rows):
    if type(rows) is not list or not 1<=len(rows)<=MAX_MEMBERS:raise ValueError('inventory count')
    out={};folds=set();dirs=set();total=0
    for r in rows:
        if type(r) is not dict or set(r)!={'path','bytes','sha256','mode'}:raise ValueError('inventory row')
        p=_path(r['path']);n=r['bytes'];h=r['sha256'];mode=r['mode']
        if type(n) is not int or not 0<=n<=MAX_FILE or not isinstance(h,str) or not re.fullmatch(r'[a-f0-9]{64}',h) or type(mode) is not int or mode not in (0o644,0o755):raise ValueError('inventory size/digest/mode')
        if p.casefold() in folds:raise ValueError('duplicate/case-colliding path')
        folds.add(p.casefold());out[p]={'path':p,'bytes':n,'sha256':h,'mode':mode};total+=n
        dirs.update('/'.join(p.split('/')[:i]) for i in range(1,len(p.split('/'))))
    if total>MAX_TOTAL or folds&{p.casefold() for p in dirs} or len({p.casefold() for p in dirs})!=len(dirs):raise ValueError('size or path prefix/case collision')
    return out


def _manifest(rows):return (json.dumps({'schema':'handoff-fixture-v1','files':sorted(rows,key=lambda r:r['path'])},sort_keys=True,separators=(',',':'))+'\n').encode('ascii')


def create_fixture(payloads,expected):
    """Only supplied in-memory fixture bytes; no scanning a filesystem."""
    inv=_inventory(expected)
    if type(payloads) is not dict or set(payloads)!=set(inv):raise ValueError('payload inventory mismatch')
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w',compression=zipfile.ZIP_STORED,allowZip64=False) as z:
        def put(path,b,mode):
            i=zipfile.ZipInfo(path,(1980,1,1,0,0,0));i.create_system=3;i.external_attr=(stat.S_IFREG|mode)<<16;i.compress_type=zipfile.ZIP_STORED;z.writestr(i,b)
        put(MANIFEST,_manifest(list(inv.values())),0o644)
        for path,r in sorted(inv.items()):
            b=payloads[path]
            if type(b) is not bytes or len(b)!=r['bytes'] or _sha(b)!=r['sha256']:raise ValueError('payload size/digest mismatch')
            put(path,b,r['mode'])
    result=buf.getvalue()
    if len(result)>MAX_ZIP:raise ValueError('archive too large')
    return result


def verify(bundle,expected):
    """External explicit inventory is required; internal manifest is not trust."""
    if type(bundle) is not bytes or not 0<len(bundle)<=MAX_ZIP:raise ValueError('archive bound')
    inv=_inventory(expected);canonical=_manifest(list(inv.values())); data={}
    try:
        with zipfile.ZipFile(io.BytesIO(bundle),'r',allowZip64=False) as z:
            members=z.infolist();seen=set();size=0
            if len(members)!=len(inv)+1 or z.comment:raise ValueError('member count or comment')
            for m in members:
                p=m.filename
                if m.orig_filename!=p:raise ValueError('truncated member name')
                if p!=MANIFEST:_path(p)
                if p.casefold() in seen:raise ValueError('duplicate/case collision')
                seen.add(p.casefold())
                r=inv.get(p) if p!=MANIFEST else {'bytes':len(canonical),'sha256':_sha(canonical),'mode':0o644}
                if r is None:raise ValueError('unexpected member')
                if m.create_system!=3 or not stat.S_ISREG(m.external_attr>>16) or stat.S_IMODE(m.external_attr>>16)!=r['mode'] or m.is_dir():raise ValueError('invalid/nonregular mode')
                if m.flag_bits&~(0x800) or m.extra or m.comment or m.compress_type!=zipfile.ZIP_STORED:raise ValueError('unsupported/encrypted archive member')
                if m.file_size!=r['bytes'] or m.file_size>MAX_FILE or m.compress_size!=m.file_size or m.compress_size>MAX_ZIP:raise ValueError('stored member size')
                size+=m.file_size
                if size>MAX_TOTAL+len(canonical):raise ValueError('total archive bound')
            # Require a simple single-volume, contiguous archive, no hidden
            # prefix/tail, unreferenced local entries or local extra fields.
            if len(bundle)<22 or bundle[-22:-18]!=b'PK\x05\x06':raise ValueError('archive end record')
            _,disk,cd_disk,disk_n,total_n,cd_size,cd_offset,comment=struct.unpack('<4s4H2LH',bundle[-22:])
            if disk or cd_disk or comment or disk_n!=len(members) or total_n!=len(members) or cd_offset!=z.start_dir or cd_offset+cd_size!=len(bundle)-22:raise ValueError('archive directory bounds')
            cursor=0
            for m in sorted(members,key=lambda v:v.header_offset):
                if m.header_offset!=cursor or cursor+30>cd_offset:raise ValueError('noncontiguous ZIP members')
                flag,method,crc,csize,usize,nlen,elen=struct.unpack_from('<HHxxxxLLLHH',bundle,cursor+6)
                if bundle[cursor:cursor+4]!=b'PK\x03\x04' or (flag,method,crc,csize,usize)!=(m.flag_bits,m.compress_type,m.CRC,m.compress_size,m.file_size) or elen or bundle[cursor+30:cursor+30+nlen]!=m.filename.encode('ascii'):raise ValueError('local header mismatch')
                cursor+=30+nlen+csize
            if cursor!=cd_offset:raise ValueError('unreferenced archive payload')
            # Reading exact bounded declared bytes triggers ZIP CRC checks independently.
            for m in members:
                with z.open(m) as file:b=file.read(m.file_size+1)
                r=inv.get(m.filename)
                if m.filename==MANIFEST:
                    if b!=canonical:raise ValueError('internal manifest differs from external expected inventory')
                else:
                    if len(b)!=r['bytes'] or _sha(b)!=r['sha256']:raise ValueError('member digest mismatch')
                    data[m.filename]=b
            if set(data)!=set(inv) or z.testzip() is not None:raise ValueError('CRC or missing member')
    except (zipfile.BadZipFile,RuntimeError,NotImplementedError,EOFError,OSError,struct.error) as e:raise ValueError('invalid archive') from e
    return data,{'status':'VERIFIED_AGAINST_DECLARED_INVENTORY','archive_sha256':_sha(bundle),'members':len(inv),'payload_bytes':sum(r['bytes'] for r in inv.values()),'crc_verified':True,'production_ready':False,'real_project_restore_authorized':False}


def restore_fixture(bundle,expected,fixture):
    """Restore only to an empty stdlib TemporaryDirectory direct scratch child.

    No path-string destination, overwrite, symlinks, broad project inventory or
    production restoration. POSIX dir-fd API only; unsupported hosts HOLD.
    """
    if type(fixture) is not tempfile.TemporaryDirectory:raise ValueError('caller fixture required')
    if not hasattr(os,'O_NOFOLLOW') or not hasattr(os,'O_DIRECTORY') or not all(f in os.supports_dir_fd for f in (os.open,os.mkdir)) or not hasattr(os,'fchmod'):raise ValueError('safe restore unsupported; verify only')
    root=Path(fixture.name); scratch=Path(tempfile.gettempdir()).resolve()
    if root.parent.resolve()!=scratch or root.resolve()!=root.absolute() or root.is_symlink():raise ValueError('not an isolated direct scratch fixture')
    data,report=verify(bundle,expected);inv=_inventory(expected)
    fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        if stat.S_IMODE(os.fstat(fd).st_mode)!=0o700 or (hasattr(os,'getuid') and os.fstat(fd).st_uid!=os.getuid()) or os.listdir(fd):raise ValueError('fixture must be empty and private')
        for p,b in sorted(data.items()):
            parts=p.split('/');cur=os.dup(fd)
            try:
                for component in parts[:-1]:
                    try:os.mkdir(component,0o700,dir_fd=cur)
                    except FileExistsError:pass
                    nxt=os.open(component,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=cur);os.close(cur);cur=nxt
                child=os.open(parts[-1],os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600,dir_fd=cur)
                with os.fdopen(child,'wb') as f:
                    f.write(b);f.flush();os.fchmod(f.fileno(),inv[p]['mode']);os.fsync(f.fileno())
                child=os.open(parts[-1],os.O_RDONLY|os.O_NOFOLLOW,dir_fd=cur)
                with os.fdopen(child,'rb') as f:
                    if stat.S_IMODE(os.fstat(f.fileno()).st_mode)!=inv[p]['mode'] or f.read(MAX_FILE+1)!=b:raise ValueError('restore read-back mismatch')
            finally:os.close(cur)
    finally:os.close(fd)
    return {**report,'status':'SCRATCH_RESTORE_VERIFIED','scratch_only':True,'restored_members':len(inv),'overwrite_allowed':False}

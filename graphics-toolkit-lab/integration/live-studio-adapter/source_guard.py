"""Exact committed starter closure and trusted local runtime checks; no rendering."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import stat
import shutil
import sys
import tempfile

MANIFEST_SHA="a5096b43c8e6beb596414d3768bbd68f8e7cd9a0e903aa4203d7eb6eed3e3901"
COMMIT="5e78f51a8851f723c7ca23572a35cebc38cbac23"
SUBTREE="studio/dot-reproduction/live-engine/dot-muse-repro-starter"
LOCK_SHA="619f09be22fe6121bc3599a595b0ff709170d7d9800ffcb3eebf9b881ae7d78b"
MAX_SOURCE_FILE=16<<20
MAX_SOURCE_BYTES=64<<20
MAX_SOURCE_ENTRIES=1800
MAX_JOBS_ENTRIES=4096
MAX_JOBS_BYTES=256<<20
SAFE=re.compile(r"[A-Za-z0-9._/-]+\Z")
SHA=re.compile(r"[0-9a-f]{64}\Z")
BLOB=re.compile(r"[0-9a-f]{40}\Z")
JOB_ID=re.compile(r"[A-Za-z0-9_-]{3,80}\Z")
ALLOWED_JOB_FILES={"decoded-asr.json","final-review.json","hook.log","hook.mp4",
                   "master.mp4","mobile.mp4","mobile.receipt.json","mobile.stage.json",
                   "mux.stage.json","pipeline.json","raw-visual.json","raw.log","raw.mp4",
                   "raw.stage.json","receipt.json","review-export.log","verify.stage.json"}
D_FLAGS=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW
F_FLAGS=os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK

# SHA entries in the committed renderer lock, plus exact local observed size/mode.
RUNTIME={
 "chromium":(196996216,0o744,"f06ec3478dea3e803728d3a59a92c1eef9d190f5667aec7b7d76dcd29abb1468"),
 "libEGL.so":(353040,0o755,"3539096108e25a532efe533a14d6336c8204bf87b59ff5257d903e11bf9615c2"),
 "libGLESv2.so":(7755704,0o755,"1ab4974aee6890886c96001a29c70d3b2135248106318eacdece1861127341f8"),
 "libvk_swiftshader.so":(5934176,0o755,"f1879f5e8a2634ed9cb62b74906efc3a2bc94a799a4240af0f7194bd699724e4"),
 "libvulkan.so.1":(753312,0o755,"60a4d9129e8ad4377ed786791d8b262982d791bd07ea4afd44a2f83d28dfe889"),
 "vk_swiftshader_icd.json":(107,0o644,"c9eef28b6b984fec220ef0abfecc40b502d46946706e47bfe97707027cb818bd"),
}
# Existing unpacking archive is inert, never copied/opened by renderer; optional known bytes only.
OPTIONAL_TAR=(14807040,0o644,"90a15ba72d918841d324603e7799329ec697a4699ed16dbfe3d6c2e91c6b23ff")
HOST={
 "node":"564f3d4289b0ce68b048c6ec3555e7b37154ff4419409c7f1319ab211609d9cd",
 "ffmpeg":"51ed6e2755d9e0a99607670e0783784be02bde417c933e7fc41ec5693b450983",
 "ffprobe":"026397cbb06826b42acfaf121526b77b4b08645ef4dd394a43ac0d0b8233f5b1",
 "fc-match":"44177d6f896e58485f9b361363b4c5e3d6031afe55d26d4091d3489b9fe5aedb",
 "python":"ffa91f4fb142089dcfe1b2b874ce8641ef1a6f55c2505b8a81ca687ed7b8e796",
}


def require(ok,msg):
    if not ok:raise ValueError(msg)


def digest(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()


def sha_bytes(data):return hashlib.sha256(data).hexdigest()


def blob_bytes(data):return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()


def safe_rel(value):
    require(type(value) is str and SAFE.fullmatch(value) is not None and len(value)<=512,"unsafe source path")
    require(all(p not in ("",".","..",".git",".cache","__pycache__","jobs") for p in value.split("/")),
            "ignored or unsafe source path")
    return value


def root_dir(p):
    p=Path(p).absolute()
    require(p.is_dir() and p.resolve(strict=True)==p,"expected trusted nonlinked local directory")
    return p


def manifest_from_bytes(raw):
    require(type(raw) is bytes and len(raw)<=256<<10 and sha_bytes(raw)==MANIFEST_SHA,
            "unrecognized committed whole-source manifest")
    m=json.loads(raw)
    require(type(m) is dict and set(m)=={"schema","commit","subtree","excluded_root_output_directory",
            "excluded_committed_files","excluded_committed_bytes","files","bytes","entries"},
            "invalid whole-source manifest schema")
    require(m["schema"]=="dot.live-studio.source-manifest.v1" and m["commit"]==COMMIT
            and m["subtree"]==SUBTREE and m["excluded_root_output_directory"]=="jobs"
            and m["excluded_committed_files"]==20 and m["excluded_committed_bytes"]==28_737_472
            and m["files"]==264 and m["bytes"]==47_235_646,"whole-source manifest origin mismatch")
    validate_rows(m["entries"])
    require(len(m["entries"])==m["files"] and sum(r["size"] for r in m["entries"])==m["bytes"],
            "whole-source count/byte mismatch")
    return m


def load_manifest():
    p=Path(__file__).resolve().with_name("trusted-source-manifest.json")
    require(p.resolve(strict=True)==p and stat.S_ISREG(p.lstat().st_mode) and p.stat().st_size<=256<<10,
            "nonregular whole-source manifest")
    return manifest_from_bytes(p.read_bytes())


def validate_rows(rows):
    require(type(rows) is list and 1<=len(rows)<=MAX_SOURCE_ENTRIES,"source inventory limit")
    result={};total=0
    for r in rows:
        require(type(r) is dict and set(r)=={"path","mode","blob","size","sha256"},"source entry schema")
        p=safe_rel(r["path"])
        require(p not in result and r["mode"] in ("100644","100755"),"duplicate/nonregular source mode")
        require(type(r["size"]) is int and 0<=r["size"]<=MAX_SOURCE_FILE,"source file byte limit")
        require(type(r["sha256"]) is str and SHA.fullmatch(r["sha256"]) and
                type(r["blob"]) is str and BLOB.fullmatch(r["blob"]),"bad source identity")
        total+=r["size"];require(total<=MAX_SOURCE_BYTES,"source total byte limit")
        result[p]=r
    return result


def open_beneath(root,rel):
    # Every component must be a real directory, final object regular; no symlink follow.
    fd=os.open(root,D_FLAGS)
    try:
        parts=rel.split("/")
        for part in parts[:-1]:
            child=os.open(part,D_FLAGS,dir_fd=fd);os.close(fd);fd=child
        return os.open(parts[-1],F_FLAGS,dir_fd=fd)
    finally:os.close(fd)


def read_source_file(root,row):
    with os.fdopen(open_beneath(root,row["path"]),"rb") as f:
        s=os.fstat(f.fileno());mode=int(row["mode"][-3:],8)
        require(stat.S_ISREG(s.st_mode) and stat.S_IMODE(s.st_mode)==mode
                and s.st_size==row["size"],"source mode/size mismatch: "+row["path"])
        data=f.read(row["size"]+1)
        require(len(data)==row["size"] and sha_bytes(data)==row["sha256"]
                and blob_bytes(data)==row["blob"],"source byte mismatch: "+row["path"])
        after=os.fstat(f.fileno())
        require(after.st_size==s.st_size and stat.S_IMODE(after.st_mode)==mode,"source changed while read")
        return data


def inspect_tree(root,rows,allow_output_jobs=True):
    """Inventory actual physical tree, then verify every expected blob; no source execution."""
    root=root_dir(root);expected=validate_rows(rows)
    expected_dirs={str(d) for p in expected for d in Path(p).parents if str(d)!="."}
    files=set();dirs=set();count=0;job_count=0;job_bytes=0
    def walk(fd,prefix="",depth=0,output=False):
        nonlocal count,job_count,job_bytes
        require(depth<=24,"source directory depth limit")
        with os.scandir(fd) as entries:
            for e in entries:
                name=e.name;rel=prefix+name
                require(SAFE.fullmatch(name) is not None and "/" not in name and name not in (".",".."),
                        "unsafe physical path")
                s=e.stat(follow_symlinks=False)
                require(stat.S_ISREG(s.st_mode) or stat.S_ISDIR(s.st_mode),"symlink/nonregular source entry: "+rel)
                if not prefix and name=="jobs" and allow_output_jobs:
                    require(stat.S_ISDIR(s.st_mode),"root output jobs must be real directory")
                    child=os.open(name,D_FLAGS,dir_fd=fd)
                    try:walk(child,"jobs/",depth+1,True)
                    finally:os.close(child)
                    continue
                if output:
                    # Only root output tree omitted, never copied or consulted by the renderer.
                    # Refuse source-like, hidden, executable and special entries even here.
                    job_count+=1
                    require(job_count<=MAX_JOBS_ENTRIES and not name.startswith("."),
                            "ignored output tree bound/hidden entry")
                    if stat.S_ISDIR(s.st_mode):
                        require((prefix=="jobs/" and JOB_ID.fullmatch(name) is not None)
                                or (prefix.count("/")==2 and name=="review"),"unknown ignored output subdirectory: "+rel)
                        child=os.open(name,D_FLAGS,dir_fd=fd)
                        try:walk(child,rel+"/",depth+1,True)
                        finally:os.close(child)
                    else:
                        require(prefix!="jobs/" and name in ALLOWED_JOB_FILES and not s.st_mode&0o111,
                                "source-like/executable ignored output entry: "+rel)
                        job_bytes+=s.st_size;require(job_bytes<=MAX_JOBS_BYTES,"ignored output byte limit")
                    continue
                safe_rel(rel)
                count+=1;require(count<=MAX_SOURCE_ENTRIES,"source physical inventory limit")
                if stat.S_ISDIR(s.st_mode):
                    require(rel in expected_dirs,"unexpected source directory: "+rel)
                    dirs.add(rel);child=os.open(name,D_FLAGS,dir_fd=fd)
                    try:walk(child,rel+"/",depth+1,False)
                    finally:os.close(child)
                else:
                    require(rel in expected,"unexpected source file: "+rel)
                    row=expected[rel]
                    require(stat.S_IMODE(s.st_mode)==int(row["mode"][-3:],8) and s.st_size==row["size"],
                            "source mode/size mismatch: "+rel)
                    files.add(rel)
    fd=os.open(root,D_FLAGS)
    try:walk(fd)
    finally:os.close(fd)
    require(files==set(expected) and dirs==expected_dirs,"missing source files/directories")
    for row in rows:read_source_file(root,row)
    return sorted(files)


def copy_exact_source(src,dst,manifest):
    """Only manifest files, after complete preflight; no traversal-based copying."""
    src=root_dir(src);rows=manifest["entries"]
    inspect_tree(src,rows)
    dst=Path(dst).absolute();require(dst.parent.resolve(strict=True)==dst.parent and not dst.exists(),"new source destination")
    dst.mkdir(mode=0o700)
    for row in rows:
        # Byte verified before creating each target. No copy2 from a changing source path.
        data=read_source_file(src,row)
        target=dst/row["path"];target.parent.mkdir(parents=True,exist_ok=True)
        with target.open("xb") as f:f.write(data)
        target.chmod(int(row["mode"][-3:],8))
    inspect_tree(src,rows)
    return inspect_tree(dst,rows,allow_output_jobs=False)


def runtime_inventory(root,lock_text,allow_tar=True,allow_generated_empty=True):
    root=root_dir(root)
    lock={}
    for line in lock_text.splitlines():
        parts=line.split()
        require(len(parts)==2,"renderer runtime lock line")
        expected,name=parts
        require(name in RUNTIME and name not in lock and SHA.fullmatch(expected),"renderer runtime lock path")
        lock[name]=expected
    require(lock=={k:v[2] for k,v in RUNTIME.items()},"renderer runtime lock mismatch")
    entries=set()
    with os.scandir(root) as scan:
        for e in scan:
            info=e.stat(follow_symlinks=False)
            # Prior trusted runtime and private capture both contain only this
            # empty generated directory. It is never copied, never populated.
            if (allow_generated_empty and e.name=="locales" and stat.S_ISDIR(info.st_mode)
                    and stat.S_IMODE(info.st_mode)==0o700):
                child=os.open(root/e.name,D_FLAGS)
                try:
                    with os.scandir(child) as contents:
                        require(next(contents,None) is None,"generated runtime locales must stay empty")
                finally:os.close(child)
                continue
            require(stat.S_ISREG(info.st_mode),"nonregular renderer runtime input")
            entries.add(e.name)
    allowed=set(RUNTIME)
    if allow_tar and "swiftshader.tar" in entries:allowed.add("swiftshader.tar")
    require(entries==allowed,"unexpected/missing renderer runtime file")
    for name in sorted(entries):
        meta=RUNTIME[name] if name in RUNTIME else OPTIONAL_TAR
        stream_runtime(root,name,meta)


def stream_runtime(root,name,meta,out=None):
    size,mode,expected=meta;dig=hashlib.sha256();count=0
    with os.fdopen(open_beneath(root,name),"rb") as f:
        s=os.fstat(f.fileno())
        require(stat.S_ISREG(s.st_mode) and stat.S_IMODE(s.st_mode)==mode and s.st_size==size,
                "renderer runtime mode/size mismatch: "+name)
        for chunk in iter(lambda:f.read(1<<20),b""):
            count+=len(chunk);require(count<=size,"renderer runtime byte overflow")
            dig.update(chunk)
            if out is not None:out.write(chunk)
    require(count==size and dig.hexdigest()==expected,"renderer runtime digest mismatch: "+name)


def copy_exact_runtime(src,dst,lock_text):
    src=root_dir(src);runtime_inventory(src,lock_text)
    dst=Path(dst).absolute();require(dst.parent.resolve(strict=True)==dst.parent and not dst.exists(),"new runtime destination")
    dst.mkdir(mode=0o700)
    for name,meta in RUNTIME.items():
        with tempfile.NamedTemporaryFile(dir=dst,delete=False) as f:
            tmp=Path(f.name)
            try:
                stream_runtime(src,name,meta,f);f.flush();os.fsync(f.fileno())
                tmp.chmod(meta[1]);os.link(tmp,dst/name)
            finally:tmp.unlink(missing_ok=True)
    runtime_inventory(src,lock_text)
    runtime_inventory(dst,lock_text,allow_tar=False,allow_generated_empty=False)
    return sorted(RUNTIME)


def verify_host():
    # Actual historical pilot Node/Python and FFmpeg/ffprobe digests, plus
    # the current reviewed local fc-match executable. No executable invocation.
    actual={}
    for name,expected in HOST.items():
        raw=sys.executable if name=="python" else shutil.which(name)
        require(raw is not None,"missing trusted host tool: "+name)
        p=Path(raw).resolve(strict=True)
        require(stat.S_ISREG(p.lstat().st_mode) and digest(p)==expected,"trusted host tool digest mismatch: "+name)
        actual[name]=str(p)
    return actual

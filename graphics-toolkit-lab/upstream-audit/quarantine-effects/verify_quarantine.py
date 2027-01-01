"""Lottie source identity check only; never imports or executes upstream."""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys

MANIFEST_SHA = "0d6c3919660bca3af3bea5de2fde9002d1aa8dd11044c562305a63d5a630923d"
COMMIT = "bede03d25d232826e0c9dca1733d542d8a7754fb"
URL = "https://github.com/airbnb/lottie-web"
TOOL = "lottie-web"
SOURCES = {
    "LICENSE.md",
    *("player/js/utils/" + p for p in (
        "PolynomialBezier.js", "bez.js", "common.js", "helpers/arrays.js",
        "pooling/bezier_length_pool.js", "pooling/segments_length_pool.js",
        "pooling/pool_factory.js", "pooling/pooling.js", "pooling/point_pool.js",
        "shapes/ShapePath.js", "shapes/shapePathBuilder.js",
    )),
}
SUPPORT = {"README.md", "MANIFEST.json", "verify_quarantine.py", "test_verify_quarantine.py"}

class VerificationError(ValueError):
    pass

def require(condition, detail):
    if not condition:
        raise VerificationError(detail)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()

def validate_path(value):
    require(isinstance(value,str) and bool(re.fullmatch(r"[A-Za-z0-9._/-]+",value)), "invalid path")
    require(all(p not in {"",".",".."} for p in value.split("/")), "unsafe path component")
    require(not PurePosixPath(value).is_absolute() and value in SOURCES, "path outside allowlist")
    return value

def read_beneath(root, rel):
    # Linux openat: no symlink traversal for any component inside quarantine.
    parts=rel.split("/")
    require(all(p not in {"",".",".."} for p in parts),"unsafe read path")
    flags=os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    directory=os.open(root,flags)
    try:
        for part in parts[:-1]:
            child=os.open(part,flags,dir_fd=directory)
            os.close(directory)
            directory=child
        fd=os.open(parts[-1],os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=directory)
        with os.fdopen(fd,"rb") as stream:
            require(stat.S_ISREG(os.fstat(stream.fileno()).st_mode),"not a regular file")
            return stream.read()
    finally:
        os.close(directory)

def inventory(root):
    require(stat.S_ISDIR(root.lstat().st_mode),"invalid root/symlink")
    files,dirs=set(),set()
    def fail_walk(err):
        raise VerificationError(str(err))
    for base, children, names in os.walk(root,followlinks=False,onerror=fail_walk):
        for name in children:
            p=Path(base)/name
            require(stat.S_ISDIR(p.lstat().st_mode),"non-directory/symlink: "+str(p))
            dirs.add(p.relative_to(root).as_posix())
        for name in names:
            p=Path(base)/name
            require(stat.S_ISREG(p.lstat().st_mode),"non-regular file/symlink: "+str(p))
            files.add(p.relative_to(root).as_posix())
    return files,dirs

def verify(root):
    root=Path(root)
    files,dirs=inventory(root)
    expected=SUPPORT|{f"{TOOL}/{p}" for p in SOURCES}
    expected_dirs={p.as_posix() for f in expected for p in PurePosixPath(f).parents if p!=PurePosixPath(".")}
    require(files==expected,f"inventory mismatch: missing={sorted(expected-files)} extra={sorted(files-expected)}")
    require(dirs==expected_dirs,f"directory mismatch: missing={sorted(expected_dirs-dirs)} extra={sorted(dirs-expected_dirs)}")
    raw=read_beneath(root,"MANIFEST.json")
    require(sha(raw)==MANIFEST_SHA,"pinned manifest SHA-256 mismatch")
    data=json.loads(raw)
    require(data["schema_version"]==1 and (data["tool"],data["url"],data["commit"])==(TOOL,URL,COMMIT),"source pin mismatch")
    seen=set()
    total=0
    for entry in data["files"]:
        rel=validate_path(entry["path"])
        require(rel not in seen,"duplicate source entry")
        seen.add(rel)
        require(entry["url"]==f"{URL}/blob/{COMMIT}/{rel}","source URL mismatch")
        require(type(entry["bytes"]) is int and entry["bytes"]>=0,"invalid file length")
        b=read_beneath(root,f"{TOOL}/{rel}")
        require(len(b)==entry["bytes"],"byte length mismatch: "+rel)
        require(sha(b)==entry["sha256"],"SHA-256 mismatch: "+rel)
        require(blob(b)==entry["git_blob"],"Git blob mismatch: "+rel)
        total+=len(b)
    require(seen==SOURCES and total==data["bytes"],"manifest inventory/total mismatch")
    return {"status":"PASS","tool":TOOL,"commit":COMMIT,"files":len(seen),"bytes":total,
            "manifest_sha256":MANIFEST_SHA,"execution_safety":"NOT_VERIFIED"}

if __name__=="__main__":
    try:
        print(json.dumps(verify(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent),indent=2))
    except (OSError, VerificationError, KeyError, TypeError, json.JSONDecodeError) as exc:
        print(f"FAIL: {exc}",file=sys.stderr)
        sys.exit(1)

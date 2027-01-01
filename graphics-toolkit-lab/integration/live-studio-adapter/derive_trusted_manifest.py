"""Read-only derivation from one reviewed public commit/subtree, no source execution."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

COMMIT="5e78f51a8851f723c7ca23572a35cebc38cbac23"
SUBTREE="studio/dot-reproduction/live-engine/dot-muse-repro-starter"
SAFE=re.compile(r"[A-Za-z0-9._/-]+\Z")


def require(ok,msg):
    if not ok:raise ValueError(msg)


def git_env():
    return {"PATH":os.environ.get("PATH","/usr/bin:/bin"),"LANG":"C.UTF-8",
            "GIT_CONFIG_NOSYSTEM":"1","GIT_CONFIG_GLOBAL":os.devnull,
            "GIT_OPTIONAL_LOCKS":"0","GIT_NO_REPLACE_OBJECTS":"1","GIT_NO_LAZY_FETCH":"1",
            "GIT_TERMINAL_PROMPT":"0","GIT_PAGER":"cat","GIT_ALLOW_PROTOCOL":""}


def derive(repo):
    # The authorized recovery checkout is a partial clone. Use its local object
    # bytes through a fresh no-remote Git metadata view instead of consulting
    # its remote config. All transports disabled; missing object = HOLD, not fetch.
    repo=Path(repo).resolve(strict=True)
    objects=repo/".git/objects"
    require(objects.is_dir() and objects.resolve(strict=True)==objects
            and not (objects/"info/alternates").exists(),"regular local object database required")
    with tempfile.TemporaryDirectory(prefix="dot-studio-git-view-") as tmp:
        meta=Path(tmp)
        (meta/"objects").mkdir();(meta/"refs").mkdir()
        (meta/"HEAD").write_text("ref: refs/heads/unused\n")
        (meta/"config").write_text("[core]\nrepositoryformatversion = 0\nbare = true\n")
        env={**git_env(),"GIT_OBJECT_DIRECTORY":str(objects)}
        return derive_objects(meta,env)


def derive_objects(meta,env):
    def git(args,allowed=(0,)):
        p=subprocess.run(["git","--git-dir",str(meta),*args],env=env,stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE,timeout=120,check=False)
        require(p.returncode in allowed,"local Git object lookup failed")
        return p
    require(git(["config","--local","--get-regexp",r"^remote\."],(0,1)).returncode==1,
            "unexpected remote config in local object view")
    require(git(["cat-file","-t",COMMIT]).stdout.strip()==b"commit","reviewed commit absent")
    raw=git(["ls-tree","-r","-z","-l","--full-tree",COMMIT,"--",SUBTREE]).stdout
    rows=[];excluded=0;excluded_bytes=0;total=0
    for line in raw.split(b"\0"):
        if not line:continue
        head,absolute=line.split(b"\t")
        mode,kind,blob,size=head.decode("ascii").split()
        absolute=absolute.decode("ascii")
        require(absolute.startswith(SUBTREE+"/") and mode in ("100644","100755")
                and kind=="blob" and size.isdecimal() and re.fullmatch(r"[0-9a-f]{40}",blob),
                "invalid source tree metadata")
        path=absolute[len(SUBTREE)+1:];size=int(size)
        require(SAFE.fullmatch(path) is not None and all(p not in ("",".","..",".git","__pycache__",".cache") for p in path.split("/")),
                "unsafe source path")
        if path.startswith("jobs/"):
            excluded+=1;excluded_bytes+=size;continue
        require(size<=16<<20,"oversize source")
        total+=size
        rows.append({"path":path,"mode":mode,"blob":blob,"size":size})
    require(len(rows)==264 and total==47_235_646 and excluded==20 and excluded_bytes==28_737_472,
            "reviewed source tree count or byte total changed")
    with subprocess.Popen(["git","--git-dir",str(meta),"cat-file","--batch"],env=env,
                          stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE) as p:
        try:
            for r in rows:
                p.stdin.write(r["blob"].encode()+b"\n");p.stdin.flush()
                require(p.stdout.readline().decode().strip().split()==[r["blob"],"blob",str(r["size"])],
                        "local source blob unavailable")
                data=p.stdout.read(r["size"])
                require(len(data)==r["size"] and p.stdout.read(1)==b"\n"
                        and hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()==r["blob"],
                        "local source blob changed")
                r["sha256"]=hashlib.sha256(data).hexdigest()
            p.stdin.close();require(p.wait(timeout=30)==0,"local Git read failed")
        except BaseException:
            p.kill();p.wait();raise
    return {"schema":"dot.live-studio.source-manifest.v1","commit":COMMIT,"subtree":SUBTREE,
            "excluded_root_output_directory":"jobs","excluded_committed_files":excluded,
            "excluded_committed_bytes":excluded_bytes,"files":len(rows),"bytes":total,
            "entries":sorted(rows,key=lambda r:r["path"])}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("local_repo");a=p.parse_args()
    print(json.dumps(derive(a.local_repo),sort_keys=True,separators=(",",":")))

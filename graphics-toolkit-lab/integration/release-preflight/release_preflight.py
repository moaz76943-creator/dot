"""Exact public snapshot and clean-receipt release preflight; read-only, no dispatch."""
from __future__ import annotations

import ast
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess

MAX_FILES=5000
MAX_BYTES=128<<20
MAX_FILE=32<<20
MAX_JSON=16<<20
SHA1=re.compile(r"[0-9a-f]{40}\Z")
SHA256=re.compile(r"[0-9a-f]{64}\Z")
SAFE=re.compile(r"[A-Za-z0-9._/-]+\Z")
EXCLUDE="CHECKPOINT.json"
RUNNER="integration/check_all.py"
SCHEMA="dot.public.snapshot.v1"
PROOF_SCHEMA="dot.public.clean-receipts.v1"
ENTRY_FIELDS={"path","mode","blob","size","sha256"}
PROOF_FIELDS={"schema","source_commit","snapshot_sha256","before_snapshot_sha256",
              "after_snapshot_sha256","clean_export","all_files_unchanged","extra_files_after",
              "default_report_sha256","native_report_sha256","scope"}


class PreflightError(ValueError):
    pass


def require(ok,reason):
    if not ok:raise PreflightError(reason)


def safe_path(value):
    require(type(value) is str and SAFE.fullmatch(value) is not None and len(value)<=512,
            "unsafe public path")
    parts=value.split("/")
    require(all(x not in ("",".","..") and x.lower()!=".git" for x in parts),"unsafe public path component")
    require(not any(x.lower()=="checkpoint.json" for x in parts),"checkpoint forbidden")
    return value


def canonical(obj):
    return json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False).encode()


def sha(data):return hashlib.sha256(data).hexdigest()


def blob(data):
    return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()


def valid_hex(v,pattern):
    return type(v) is str and pattern.fullmatch(v) is not None


def _unique(pairs):
    out={}
    for k,v in pairs:
        require(k not in out,"duplicate JSON key")
        out[k]=v
    return out


def _constant(_):raise PreflightError("nonfinite JSON")


def parse_bytes(data):
    require(type(data) is bytes and len(data)<=MAX_JSON,"bounded JSON bytes required")
    try:return json.loads(data,object_pairs_hook=_unique,parse_constant=_constant)
    except (ValueError,UnicodeError,RecursionError) as exc:raise PreflightError("invalid JSON") from exc


def git_env():
    # Fixed read-only Git commands, no paging, hooks, configuration overrides, or lazy fetch.
    return {"PATH":os.environ.get("PATH","/usr/bin:/bin"),"LANG":"C.UTF-8",
            "GIT_CONFIG_NOSYSTEM":"1","GIT_CONFIG_GLOBAL":os.devnull,
            "GIT_OPTIONAL_LOCKS":"0","GIT_NO_REPLACE_OBJECTS":"1",
            "GIT_NO_LAZY_FETCH":"1","GIT_TERMINAL_PROMPT":"0","GIT_PAGER":"cat"}


def git(repo,args,allowed=(0,)):
    p=subprocess.run(["git","-C",str(repo),*args],env=git_env(),stdout=subprocess.PIPE,
                     stderr=subprocess.PIPE,timeout=120,check=False)
    require(p.returncode in allowed,"read-only local Git failed")
    return p.stdout,p.returncode


def committed_manifest(repo,commit):
    """Generate explicit candidate manifest from exact local commit; no checkpoint bytes read."""
    require(valid_hex(commit,SHA1),"full exact SHA1 commit required")
    repo=Path(repo).resolve(strict=True)
    require(repo.is_dir(),"local repository required")
    # Refuse partial clone/promisor repositories rather than risk implicit object retrieval.
    _,rc=git(repo,["config","--local","--get-regexp",r"^(extensions\.partialclone|remote\..*\.promisor)$"],(0,1))
    require(rc==1,"partial/promisor repository refused")
    typ,_=git(repo,["cat-file","-t",commit]);require(typ.strip()==b"commit","expected commit object")
    raw,_=git(repo,["ls-tree","-r","-z","-l","--full-tree",commit])
    rows=[];seen=set();total=0;excluded=[]
    for line in raw.split(b"\0"):
        if not line:continue
        head,path=line.split(b"\t",1)
        mode,kind,key,size=head.decode("ascii").split()
        path=path.decode("ascii")
        if path==EXCLUDE:
            excluded.append(path);continue
        safe_path(path)
        require(path not in seen and kind=="blob" and mode in ("100644","100755"),
                "duplicate or nonregular committed tree entry")
        require(valid_hex(key,SHA1) and size.isdecimal(),"invalid committed blob metadata")
        size=int(size);require(size<=MAX_FILE,"public file exceeds size cap")
        seen.add(path);total+=size
        require(len(seen)<=MAX_FILES and total<=MAX_BYTES,"public snapshot limit")
        rows.append({"path":path,"mode":mode,"blob":key,"size":size})
    # One fixed read-only cat-file process; verify individual Git blob and SHA-256.
    with subprocess.Popen(["git","-C",str(repo),"cat-file","--batch"],env=git_env(),
                          stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE) as p:
        try:
            for row in rows:
                p.stdin.write(row["blob"].encode()+b"\n");p.stdin.flush()
                header=p.stdout.readline().decode("ascii").strip().split()
                require(header==[row["blob"],"blob",str(row["size"])],"missing or inconsistent local blob")
                data=p.stdout.read(row["size"])
                require(len(data)==row["size"] and p.stdout.read(1)==b"\n" and blob(data)==row["blob"],
                        "local blob identity mismatch")
                row["sha256"]=sha(data)
            p.stdin.close()
            require(p.wait(timeout=30)==0,"read-only cat-file failed")
        except BaseException:
            p.kill();p.wait();raise
    return make_manifest(commit,rows,excluded)


def make_manifest(commit,rows,excluded=()):
    require(valid_hex(commit,SHA1),"invalid source commit")
    require(type(rows) in (list,tuple) and 1<=len(rows)<=MAX_FILES,"manifest inventory limit")
    require(list(excluded) in ([],[EXCLUDE]),"unexpected omitted tracked paths")
    seen=set();total=0
    for row in rows:
        require(type(row) is dict and set(row)==ENTRY_FIELDS,"invalid manifest row")
        path=safe_path(row["path"])
        require(path not in seen and row["mode"] in ("100644","100755"),"duplicate or invalid regular mode")
        require(valid_hex(row["blob"],SHA1) and valid_hex(row["sha256"],SHA256),"missing file identity")
        require(type(row["size"]) is int and 0<=row["size"]<=MAX_FILE,"invalid file size")
        seen.add(path);total+=row["size"]
        require(total<=MAX_BYTES,"public snapshot byte cap")
    body={"schema":SCHEMA,"source_commit":commit,"excluded":list(excluded),
          "entries":sorted(rows,key=lambda r:r["path"])}
    return dict(body,snapshot_sha256=sha(canonical(body)))


def verify_manifest(manifest,committed):
    require(type(manifest) is dict and set(manifest)=={"schema","source_commit","excluded","entries","snapshot_sha256"},
            "explicit manifest required")
    expected=make_manifest(manifest["source_commit"],manifest["entries"],manifest["excluded"])
    require(manifest==expected and manifest==committed,"public manifest differs from exact committed snapshot")


def walk_files(root):
    expected=set();dirs=set()
    for base,subdirs,files in os.walk(root,followlinks=False):
        for name in subdirs:
            p=Path(base)/name;rel=p.relative_to(root).as_posix()
            safe_path(rel)
            require(stat.S_ISDIR(p.lstat().st_mode),"nonregular directory or symlink")
            dirs.add(rel)
            require(len(dirs)<=MAX_FILES*8,"export directory limit")
        for name in files:
            p=Path(base)/name;rel=p.relative_to(root).as_posix()
            safe_path(rel)
            require(stat.S_ISREG(p.lstat().st_mode),"nonregular file or symlink")
            expected.add(rel)
        require(len(expected)<=MAX_FILES,"export inventory limit")
    return expected,dirs


def read_regular(root,rel):
    safe_path(rel);parts=rel.split("/")
    flags=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW
    fd=os.open(root,flags)
    try:
        for part in parts[:-1]:
            child=os.open(part,flags,dir_fd=fd);os.close(fd);fd=child
        leaf=os.open(parts[-1],os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=fd)
        with os.fdopen(leaf,"rb") as f:
            st=os.fstat(f.fileno())
            require(stat.S_ISREG(st.st_mode) and st.st_size<=MAX_FILE,"nonregular or oversized export")
            data=f.read(MAX_FILE+1)
            require(len(data)==st.st_size,"export changed during read")
            mode=stat.S_IMODE(st.st_mode)
            require(mode in (0o644,0o755),"export mode must be exact 0644/0755")
            return data,"100755" if mode==0o755 else "100644"
    finally:os.close(fd)


def verify_export(root,manifest):
    root=Path(root).absolute()
    require(root.resolve(strict=True)==root and root.is_dir(),"clean regular export root required")
    rebuilt=make_manifest(manifest["source_commit"],manifest["entries"],manifest["excluded"])
    require(rebuilt==manifest,"manifest digest mismatch")
    actual,dirs=walk_files(root);expected={r["path"] for r in manifest["entries"]}
    require(actual==expected,"export path inventory mismatch")
    expected_dirs={str(p) for name in expected for p in Path(name).parents if str(p)!="."}
    require(dirs==expected_dirs,"extra/missing export directories")
    for r in manifest["entries"]:
        data,mode=read_regular(root,r["path"])
        require((mode,len(data),blob(data),sha(data))==(r["mode"],r["size"],r["blob"],r["sha256"]),
                "export blob/mode/size/SHA mismatch: "+r["path"])
    return {"snapshot_sha256":manifest["snapshot_sha256"],"files":len(actual),"verified":True}


def literal(node,env):
    if isinstance(node,ast.Constant) and type(node.value) in (str,bool,int):
        return node.value
    if isinstance(node,(ast.Tuple,ast.List)):
        return tuple(literal(x,env) for x in node.elts)
    if isinstance(node,ast.Name) and node.id in env:return env[node.id]
    if isinstance(node,ast.BinOp) and isinstance(node.op,ast.Add):
        a,b=literal(node.left,env),literal(node.right,env)
        require(type(a) is tuple and type(b) is tuple,"unsupported literal concatenation")
        return a+b
    raise PreflightError("runner fixed closure is not static")


def closure_from_runner(data):
    """AST inspection only. Never imports or executes the runner."""
    require(type(data) is bytes and len(data)<=MAX_FILE,"bounded runner source")
    tree=ast.parse(data)
    assignments={}
    for n in tree.body:
        if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name):
            assignments[n.targets[0].id]=n.value
    env={}
    for name in ("FIXED_INPUTS","NATIVE_INPUTS","GENERATED_EVIDENCE","NATIVE_EVIDENCE","PROTECTED_PRIOR"):
        env[name]=literal(assignments[name],env)
        require(type(env[name]) is tuple,"runner paths must be tuple")
        for path in env[name]:safe_path(path)
    checks=[]
    for c in assignments["CHECKS"].elts:
        require(isinstance(c,ast.Call) and isinstance(c.func,ast.Name) and c.func.id=="Check"
                and len(c.args)==5,"unreviewed check declaration")
        name,cwd,exe,args,files=(literal(v,env) for v in c.args)
        flags={kw.arg:literal(kw.value,env) for kw in c.keywords}
        require(set(flags)<={"integrity","native","isolated"} and all(type(v) is bool for v in flags.values()),
                "unknown check flags")
        require(type(name) is str and type(files) is tuple and type(args) is tuple,"invalid check declaration")
        safe_path(cwd);paths=tuple(safe_path(cwd+"/"+safe_path(f)) for f in files)
        checks.append((name,paths,flags.get("native",False),flags.get("isolated",False)))
    require(len(checks)==len({c[0] for c in checks}) and checks,"duplicate or empty checks")
    stage=next((n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="stage_fixture"),None)
    require(stage is not None,"missing isolated fixture staging function")
    # Explicit allowed staging shape: local paths from Check.files, static extensions.
    names_loads=[n for n in ast.walk(stage) if isinstance(n,ast.Name) and n.id=="names"]
    extends=[n for n in ast.walk(stage) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)
             and isinstance(n.func.value,ast.Name) and n.func.value.id=="names" and n.func.attr=="extend"]
    # One initialization, one copy iteration, and one load per static extension.
    require(len(names_loads)==len(extends)+2,"unreviewed fixture name mutations")
    definitions=[n for n in ast.walk(stage) if isinstance(n,ast.Assign)
                 and any(isinstance(x,ast.Name) and x.id=="names" for x in n.targets)]
    shape=ast.parse('[f"{check.cwd}/{name}" for name in check.files]',mode="eval").body
    require(len(definitions)==1 and ast.dump(definitions[0].value)==ast.dump(shape),
            "unreviewed isolated fixture file list")
    require(any(isinstance(n,ast.For) and isinstance(n.iter,ast.Name) and n.iter.id=="names"
                for n in ast.walk(stage)),"missing fixture source iteration")
    extra=set()
    for call in extends:
        require(len(call.args)==1 and not call.keywords,"unreviewed isolated stage extension")
        values=literal(call.args[0],env)
        require(type(values) is tuple,"isolated stage closure must be static")
        extra.update(safe_path(x) for x in values)
    common=set(env["FIXED_INPUTS"])|set(env["PROTECTED_PRIOR"])
    default=common|{p for _,paths,native,_ in checks if not native for p in paths}
    native=common|set(env["NATIVE_INPUTS"])|{p for _,paths,_,_ in checks for p in paths}
    required=native|extra|{RUNNER}
    require(extra<=native,"staged fixture closure missing from runner native input inventory")
    return {"required":sorted(required),"default_inputs":sorted(default),"native_inputs":sorted(native),
            "default_checks":[name for name,_,native,_ in checks if not native],
            "native_checks":[name for name,_,_,_ in checks],
            "isolated_fixture_extra":sorted(extra)}


def verify_raw_report(raw,expected_names,expected_inputs,manifest,native):
    report=parse_bytes(raw)
    require(type(report) is dict and report.get("all_pass") is True and report.get("input_hashes_stable") is True
            and report.get("production_ready") is False and report.get("native_segment_requested") is native
            and report.get("quarantine_execution")=="NOT_ATTEMPTED","clean check report status mismatch")
    checks=report.get("checks")
    require(type(checks) is list and all(type(c) is dict and c.get("status")=="PASS"
                                       and type(c.get("exit_code")) is int and c["exit_code"]==0 for c in checks),"check group failed")
    require([c.get("name") for c in checks]==expected_names,"missing or unexpected clean check groups")
    refs={r["path"]:r["sha256"] for r in manifest["entries"]}
    expected={k:refs[k] for k in expected_inputs}
    require(report.get("input_sha256_before")==expected and report.get("input_sha256_after")==expected,
            "raw check report not bound to exact snapshot inputs")


def verify_release(*,manifest,committed,clean_root,proof_bytes,default_bytes,native_bytes,trusted_proof_sha256):
    """Trusted auditor must independently bind actual clean export runs; no release side effect."""
    verify_manifest(manifest,committed)
    verify_export(clean_root,manifest)
    runner,_=read_regular(Path(clean_root).absolute(),RUNNER)
    closure=closure_from_runner(runner)
    available={r["path"] for r in manifest["entries"]}
    require(set(closure["required"])<=available,
            "committed snapshot lacks fixed/protected or staged fixture path: "+str(sorted(set(closure["required"])-available)))
    require(valid_hex(trusted_proof_sha256,SHA256) and sha(proof_bytes)==trusted_proof_sha256,
            "no independently pinned clean auditor receipt")
    p=parse_bytes(proof_bytes);require(type(p) is dict and set(p)==PROOF_FIELDS,"clean proof receipt schema")
    snapshot=manifest["snapshot_sha256"]
    require(p["schema"]==PROOF_SCHEMA and p["scope"]=="EXACT_PUBLIC_CLEAN_EXPORT"
            and p["source_commit"]==manifest["source_commit"]
            and p["snapshot_sha256"]==p["before_snapshot_sha256"]==p["after_snapshot_sha256"]==snapshot
            and p["clean_export"] is True and p["all_files_unchanged"] is True
            and type(p["extra_files_after"]) is int and p["extra_files_after"]==0
            and p["default_report_sha256"]==sha(default_bytes) and p["native_report_sha256"]==sha(native_bytes),
            "stale or mismatched clean audit receipt")
    verify_raw_report(default_bytes,closure["default_checks"],closure["default_inputs"],manifest,False)
    verify_raw_report(native_bytes,closure["native_checks"],closure["native_inputs"],manifest,True)
    return {"status":"EXACT_SNAPSHOT_CHECKS_VERIFIED","snapshot_sha256":snapshot,
            "source_commit":manifest["source_commit"],"publishable_snapshot_checks":True,
            "publication_authorized":False,"actual_clean_receipt_pin":trusted_proof_sha256}


def verify_committed_release(repo,commit,*,manifest,clean_root,proof_bytes,default_bytes,native_bytes,
                             trusted_proof_sha256):
    """Production-facing local checker derives committed tree itself, never trusts a supplied tree."""
    committed=committed_manifest(repo,commit)
    return verify_release(manifest=manifest,committed=committed,clean_root=clean_root,
                          proof_bytes=proof_bytes,default_bytes=default_bytes,native_bytes=native_bytes,
                          trusted_proof_sha256=trusted_proof_sha256)

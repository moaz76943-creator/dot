"""Original bounded read-only source symbol map (no source execution)."""
from __future__ import annotations
import ast
from dataclasses import dataclass
import os
import re
import subprocess
from pathlib import Path

MAX_FILES=80
MAX_FILE_BYTES=128*1024
MAX_TOTAL=4*1024*1024
MAX_SYMBOLS=2500
MAX_QUERY=120
MAX_MAP_BYTES=65536
COMMIT=re.compile(r"[0-9a-f]{40}")
PATH=re.compile(r"(?:(?:engine_snapshot/(?:engine|qa)|graphics/core)/(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*\.(?:py|mjs|js)|studio\.py|job_receipts\.py)")
NAME=re.compile(r"[A-Za-z_$][A-Za-z0-9_$]{0,79}")
# A deliberately narrow line recognizer. No expression, literal/default, comment or body copied.
JS=re.compile(r"^\s*(?:export\s+(?:default\s+)?)?(?:(?:async\s+)?function\s*\*?\s+([\w$]+)\s*\(([^)]{0,250})\)|class\s+([\w$]+)\b|(?:const|let)\s+([\w$]+)\s*=\s*(?:async\s+)?\(([^)]{0,250})\)\s*=>)")
EXCLUDE={"vendor","models","assets","private","quarantine","upstream-audit","secrets","samples","sample","fixture","fixtures","proof","evidence","recovery","instructions"}

@dataclass(frozen=True)
class Symbol:
    path:str
    line:int
    kind:str
    name:str
    parameters:tuple[str,...]|None=()
    def display(self):
        return f"{self.path}:{self.line} {self.kind} {self.name}"+("("+(",".join(self.parameters) if self.parameters is not None else "...?")+")" if self.kind=="fn" else "")

def valid_path(p):
    if type(p) is not str or len(p)>180 or not PATH.fullmatch(p):
        raise ValueError("path outside allowed code namespace")
    parts=p.split("/")
    if any(x.lower() in EXCLUDE or x.lower().startswith(("secret","private","checkpoint","agent","auth","token","credential","config","model","version","log","raw","backup")) for x in parts[1:]):
        raise ValueError("excluded namespace")
    if p.endswith(".test.mjs") or parts[-1].startswith(("test_","bench","measure","run-")):
        raise ValueError("test/benchmark/execution script excluded")
    return p

def git(repo,*args):
    env={"PATH":os.defpath,"HOME":"/nonexistent","LANG":"C.UTF-8","LC_ALL":"C.UTF-8",
         "GIT_CONFIG_NOSYSTEM":"1","GIT_CONFIG_GLOBAL":"/dev/null",
         "GIT_NO_LAZY_FETCH":"1","GIT_OPTIONAL_LOCKS":"0","GIT_TERMINAL_PROMPT":"0"}
    return subprocess.check_output(["git","--no-replace-objects","-C",repo,*args],env=env,timeout=10,stderr=subprocess.DEVNULL)

def load_blobs(repo,commit,allowlist):
    if type(commit) is not str or not COMMIT.fullmatch(commit):
        raise ValueError("exact commit required")
    if type(allowlist) is not list or not 1<=len(allowlist)<=MAX_FILES:
        raise ValueError("explicit bounded reviewed allowlist required")
    paths=[valid_path(p) for p in allowlist]
    if len(set(paths))!=len(paths):raise ValueError("duplicate path")
    if git(repo,"cat-file","-t",commit)!=b"commit\n":raise ValueError("not a commit")
    result={};total=0
    for p in sorted(paths):
        record=git(repo,"ls-tree","-z",commit,"--",p)
        if not record.endswith(b"\0") or record.count(b"\0")!=1:
            raise ValueError("missing or ambiguous tracked path")
        mode_type, name=record[:-1].split(b"\t",1)
        mode,kind,sha=mode_type.decode("ascii").split()
        if name.decode("utf-8")!=p or (mode,kind)!=("100644","blob") or not COMMIT.fullmatch(sha):
            raise ValueError("must be exact regular reviewed source blob")
        size=int(git(repo,"cat-file","-s",sha))
        if not 0<size<=MAX_FILE_BYTES or total+size>MAX_TOTAL:
            raise ValueError("source byte budget exceeded")
        b=git(repo,"cat-file","blob",sha)
        if len(b)!=size or b"\0" in b:
            raise ValueError("binary or size mismatch")
        result[p]=b;total+=size
    return result

def parse_python(path,text):
    tree=ast.parse(text,filename=path)
    rows=[]
    def walk(body,scope=()):
        for n in body:
            if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)):
                typ=n.args
                args=[x.arg for x in typ.posonlyargs+typ.args]
                if typ.vararg:args.append(typ.vararg.arg)
                args.extend(x.arg for x in typ.kwonlyargs)
                if typ.kwarg:args.append(typ.kwarg.arg)
                comps=scope+(n.name,)
                if all(NAME.fullmatch(v) for v in (*comps,*args)):
                    rows.append(Symbol(path,n.lineno,"fn",".".join(comps),tuple(args)))
                # Nested local definitions omitted; available in source on demand.
            elif isinstance(n,ast.ClassDef):
                comps=scope+(n.name,)
                if all(NAME.fullmatch(v) for v in comps):
                    rows.append(Symbol(path,n.lineno,"class",".".join(comps)))
                    if len(comps)<5:walk(n.body,comps)
    walk(tree.body)
    return rows

def js_args(value):
    # Omit complex destructuring/default values completely: names are simple only.
    out=[]
    for q in value.split(","):
        q=q.strip()
        if not q:continue
        q=q.removeprefix("...").split("=",1)[0].strip()
        if not NAME.fullmatch(q):return None
        out.append(q)
    return tuple(out)

def parse_js(path,text):
    # Skip lines within standard block comments; tagged strings/templates can
    # fool this narrow recognizer, hence the output is navigation only.
    rows=[];in_comment=False
    for line_no,line in enumerate(text.splitlines(),1):
        line=line.strip()
        if in_comment:
            if "*/" in line:in_comment=False
            continue
        if line.startswith("/*"):
            in_comment="*/" not in line
            continue
        if line.startswith("//"):continue
        m=JS.match(line)
        if not m:continue
        fn,args,cls,arrow,aa=m.groups()
        name=fn or cls or arrow
        if NAME.fullmatch(name):
            rows.append(Symbol(path,line_no,"class" if cls else "fn",name,js_args(args if fn else aa) if not cls else ()))
    return rows

def build_map(blobs):
    if type(blobs) is not dict or not 1<=len(blobs)<=MAX_FILES:
        raise ValueError("bounded blob dictionary required")
    rows=[];total=0
    for p,b in sorted(blobs.items()):
        valid_path(p)
        if type(b) is not bytes or not 0<len(b)<=MAX_FILE_BYTES or total+len(b)>MAX_TOTAL or b"\0" in b:
            raise ValueError("invalid source bytes")
        total+=len(b);s=b.decode("utf-8")
        rows.extend(parse_python(p,s) if p.endswith(".py") else parse_js(p,s))
        if len(rows)>MAX_SYMBOLS:
            raise ValueError("symbol budget exceeded")
    return tuple(rows)

def words(value):
    # camelCase and snake_case both become term sequences.
    return set(re.findall(r"[a-z0-9]+",re.sub(r"([a-z0-9])([A-Z])",r"\1 \2",value).lower()))

def search(symbols,query,limit=8):
    if type(query) is not str or not 1<=len(query)<=MAX_QUERY or type(limit) is not int or not 1<=limit<=12:
        raise ValueError("bounded query and 1..12 result limit")
    q=words(query)
    if not q:raise ValueError("empty lexical query")
    scored=[]
    for row in symbols:
        n=words(row.name)
        p=words(row.path)
        a=words(" ".join(row.parameters or ()))
        score=5*len(q&n)+2*len(q&p)+len(q&a)
        if query.casefold()==row.name.casefold():score+=50
        if score:scored.append((score,row))
    scored.sort(key=lambda x:(-x[0],x[1].path,x[1].line,x[1].name))
    return [(s,r.display()) for s,r in scored[:limit]]

def compact_map(symbols,budget=MAX_MAP_BYTES):
    if type(budget) is not int or not 1<=budget<=MAX_MAP_BYTES:raise ValueError("invalid map budget")
    lines=[];used=0
    for r in symbols:
        line=r.display()
        n=len(line.encode("utf-8"))+1
        if used+n>budget:break
        lines.append(line);used+=n
    return "\n".join(lines)+("\n" if lines else "")

if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description="Read-only navigation map of explicit trusted source paths")
    parser.add_argument("--commit",required=True)
    parser.add_argument("--paths",nargs="+",required=True)
    parser.add_argument("--query");parser.add_argument("--limit",type=int,default=8)
    parser.add_argument("--budget",type=int,default=MAX_MAP_BYTES)
    opts=parser.parse_args()
    repo=str(Path(__file__).resolve().parents[2])
    m=build_map(load_blobs(repo,opts.commit,opts.paths))
    if opts.query:
        for _,v in search(m,opts.query,opts.limit):print(v)
    else:
        print(compact_map(m,opts.budget),end="")

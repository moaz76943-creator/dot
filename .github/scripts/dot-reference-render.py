#!/usr/bin/env python3
"""Manual public GitHub-hosted reference only. No secrets, no publishing, no user code inputs.
Not an adoption bypass: strict Dot env drift remains HOLD for full studio execution."""
from __future__ import annotations
import hashlib, json, os, platform, re, subprocess, sys, time, urllib.request
from pathlib import Path

REPO="moaz76943-creator/dot"
DISABLING_FLAGS={"--no-sandbox","--disable-setuid-sandbox","--disable-seccomp-filter-sandbox","--disable-namespace-sandbox","--disable-gpu-sandbox","--disable-sandbox"}
SOURCE="studio/dot-reproduction/live-engine/dot-muse-repro-starter"
BOOTSTRAP="studio/dot-reproduction/live-engine/bootstrap/runtime-lock.json"
REF="oven-director-v3.html"
EXPECTED_REF="bff653b0dbae2c2a09651d30b0ba90d1903a5bc9772afefa150a4b22dc5af7f9"
CHROME_URL="https://registry.npmjs.org/@sparticuz/chromium/-/chromium-141.0.0.tgz"
CHROME_SHA="a7d30eaa6afa9a7ba7594cfa6c0a47b9769011285261b583dca8f406ba89e085"
CHROME_BYTES=69096975
RUNTIME="tools/renderer-runtime/run.sh"
RUNTIME_SHA="487ac5aa25b773e5426a8fa1307876c8949b30de8afd09b0ead807909b2abf8c"
CHECKSUMS="tools/renderer-runtime/sha256sums.txt"
CHECKSUMS_SHA="4d9d35d0f41a01d4799ce7a8f9d0614827bb1c806c395d5cd1f4124a7ba196ea"
CLI="tools/givemotion/package/src/cli.js"
CLI_SHA="35e915543059ed2238635a537d30ce3e93f57142ee01adf0dd6ae629bd94b957"
PHOTOS={
 "oven-closed.png":"8d943dd937ff502c4cee531602e90cad1efe8571cf7ff6d4d9b95edfb21b0619",
 "oven-open.png":"d2cf861b54a21ff060b005a95fbfccfdc036191cf1fae2fc47be6e3f10f6ba1a",
 "oven-controls.png":"cb744187c1dffaafb176fa07c45c9cabb92d7e7a7667040fd3524957f475b3a6",
 "oven-cool-manual.png":"8e155653da0b753a89cc93d3fa933622e0612d5c1110308eff4be2311264cfb0",
 "oven-side-open.png":"969b74a9c4910c13f1802470d71395859c714362298235d21e0a981036ccb651",
 "oven-glass-macro.png":"102f4581dcf449569b6f472f8b2e9dfe58ea74042821a64306e8480c5852a052",
}
def sha(path):
 h=hashlib.sha256()
 with Path(path).open("rb") as f:
  for b in iter(lambda:f.read(1048576),b""):h.update(b)
 return h.hexdigest()
def dump(path,data):
 Path(path).write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n")
def first(args):
 return subprocess.check_output(args,text=True,stderr=subprocess.STDOUT,timeout=30).splitlines()[0]
def verify_file(root,name,expected):
 p=(root/name).resolve()
 if not p.is_relative_to(root.resolve()) or not p.is_file() or p.is_symlink():raise ValueError("missing/unsafe source path: "+name)
 value=sha(p)
 if value!=expected:raise ValueError("source hash mismatch: "+name)
 return {"path":name,"sha256":value,"bytes":p.stat().st_size}
def source_verify(source,boot):
 lock=json.loads((source/"LOCK.json").read_text())
 engine=source/"engine_snapshot"
 starters={REF:EXPECTED_REF}
 starters.update({"projects/oven_window_avoid_repeated_opening/work/"+name:h for name,h in PHOTOS.items()})
 engines={RUNTIME:RUNTIME_SHA,CHECKSUMS:CHECKSUMS_SHA,CLI:CLI_SHA}
 # Verify all executable renderer files against repository lock, not merely the entry point.
 prefix="tools/givemotion/package/src/"
 actual={str(p.relative_to(engine)) for p in (engine/prefix).rglob("*") if p.is_file()}
 recorded={n for n in lock["engine"] if n.startswith(prefix)}
 if actual!=recorded:raise ValueError("renderer file set differs from recorded lock")
 engines.update({k:lock["engine"][k] for k in recorded})
 for name,h in starters.items():
  if lock["starter"].get(name)!=h:raise ValueError("reference differs from reviewed source lock: "+name)
 for name,h in engines.items():
  if lock["engine"].get(name)!=h:raise ValueError("renderer differs from reviewed source lock: "+name)
 if engines[CLI]!=CLI_SHA:raise ValueError("CLI fixed anchor differs")
 files=[verify_file(source,n,h) for n,h in sorted(starters.items())]+[{"scope":"engine_snapshot",**verify_file(engine,n,h)} for n,h in sorted(engines.items())]
 bootstrap=json.loads(boot.read_text())
 candidates=[x for x in bootstrap["files"] if x["path"]=="renderer-runtime-cache/sparticuz-chromium-141.0.0.tgz"]
 if len(candidates)!=1:raise ValueError("Chromium bootstrap record missing")
 chrome=candidates[0]
 if (chrome["url"],chrome["sha256"],chrome["bytes"])!=(CHROME_URL,CHROME_SHA,CHROME_BYTES):raise ValueError("Chromium bootstrap identity drift")
 return lock, {"pass":True,"source_lock_sha256":sha(source/"LOCK.json"),"bootstrap_lock_sha256":sha(boot),"files":files,"chromium":chrome}
def download_chromium(path):
 req=urllib.request.Request(CHROME_URL,headers={"User-Agent":"DotCanonicalReference/1"})
 with urllib.request.urlopen(req,timeout=120) as r, path.open("xb") as out:
  if r.geturl()!=CHROME_URL:raise ValueError("Unexpected Chromium redirect")
  size=0
  for chunk in iter(lambda:r.read(1048576),b""):
   size+=len(chunk)
   if size>CHROME_BYTES:raise ValueError("Chromium download exceeds lock")
   out.write(chunk)
 if size!=CHROME_BYTES or sha(path)!=CHROME_SHA:raise ValueError("Chromium archive hash/size mismatch")
def versions(lock):
 font=subprocess.check_output(["fc-match","-f","%{file}","Arial:style=Bold"],text=True,timeout=30).strip()
 actual={"os":platform.platform(),"system":platform.system(),"machine":platform.machine(),"cpus":os.cpu_count(),"image_os":os.getenv("ImageOS"),"image_version":os.getenv("ImageVersion"),"python":platform.python_version(),"node":first(["node","-v"]),"ffmpeg":first(["ffmpeg","-version"]),"ffprobe":first(["ffprobe","-version"]),"arial_bold_sha":sha(font),"arial_bold_filename":Path(font).name}
 expected={k:lock["versions"][k] for k in ("node","ffmpeg","arial_bold_sha")}
 actual["expected_visual_versions"]=expected
 actual["drift"]={k:{"expected":v,"actual":actual[k]} for k,v in expected.items() if actual[k]!=v}
 actual["strict_dot_visual_host_match"]=not bool(actual["drift"])
 actual["strict_full_studio_match"]=False # model/TTS/ASR runtime not tested at all in this visual benchmark.
 if actual["node"]!=expected["node"]:raise ValueError("Pinned Node version mismatch")
 if actual["system"]!="Linux" or actual["machine"] not in ("x86_64","AMD64"):raise ValueError("unsupported hosted platform")
 return actual
def probe(video):
 info=json.loads(subprocess.check_output(["ffprobe","-v","error","-count_frames","-show_streams","-show_format","-of","json",str(video)],text=True,timeout=60))
 vs=[s for s in info["streams"] if s["codec_type"]=="video"]
 if len(vs)!=1 or len(info["streams"])!=1:raise ValueError("sample is not a single silent video stream")
 v=vs[0]
 if (v["width"],v["height"],int(v["nb_read_frames"]),v["r_frame_rate"],v["codec_name"])!=(1080,1920,60,"30/1","h264"):raise ValueError("invalid native 1080/30/60 H264 frame clock")
 dur=float(info["format"]["duration"])
 if abs(dur-2)>0.05:raise ValueError("invalid reference duration")
 return info,{"path":video.name,"sha256":sha(video),"bytes":video.stat().st_size,"width":1080,"height":1920,"frame_count":60,"fps":30,"codec":"h264","duration_s":dur,"audio_stream_count":0}
def framehash(video,out):
 with out.open("wb") as f:subprocess.run(["ffmpeg","-v","error","-i",str(video),"-map","0:v:0","-f","framehash","-hash","sha256","-"],stdout=f,check=True,timeout=60)
 if sum(1 for line in out.read_text().splitlines() if line and not line.startswith("#"))!=60:raise ValueError("decoded frame hash count mismatch")
 return sha(out)
def own_children(pid):
 # Traverse only this launched process tree. Read-only /proc inspection;
 # do not read any unrelated process arguments or modify security settings.
 found=set();visit=[pid]
 while visit:
  current=visit.pop()
  if current in found:continue
  found.add(current)
  try:
   for task in Path(f"/proc/{current}/task").iterdir():
    try:visit.extend(map(int,(task/"children").read_text().split()))
    except (OSError,ValueError):pass
  except OSError:pass
 return found

def sandbox_sample(pid,chromium,seen):
 descendants=own_children(pid)
 known_browser={key[0] for key,row in seen.items() if row["role"]=="browser" and row["identity"]=="kernel_exe"}
 for child in sorted(descendants):
  path=Path(f"/proc/{child}")
  try:
   identity="kernel_exe"
   try:
    exe=(path/"exe").resolve(strict=True)
    if exe!=chromium:continue
   except PermissionError:
    # The native sandbox may prevent ptrace-style reading of its renderer's exe.
    # Inspect only the descendants of an already proven matching browser.
    if not any(child in own_children(b) for b in known_browser if b in descendants):continue
    identity="verified_browser_descendant_exact_argv0"
   args=(path/"cmdline").read_bytes().decode("utf-8","replace").split("\x00")
   if identity!="kernel_exe" and (not args or args[0]!=str(chromium)):continue
   flags={a.split("=",1)[0] for a in args if a.startswith("--")}
   status={}
   for line in (path/"status").read_text().splitlines():
    k,_,v=line.partition(":")
    if k in ("NoNewPrivs","Seccomp","Seccomp_filters"):status[k]=v.strip()
   roles=[a.split("=",1)[1] for a in args if a.startswith("--type=")]
   role=roles[0] if roles else "browser"
   if role=="browser" and identity=="kernel_exe":known_browser.add(child)
   key=(child,role)
   seen[key]={"role":role,"identity":identity,"sandbox_disabling_flags":sorted(flags&DISABLING_FLAGS),"kernel":status}
  except (OSError,ValueError,IndexError):pass

def render(source,chrome,cache,dest,log,sandbox_report):
 engine=source/"engine_snapshot"
 args=["bash",str(engine/RUNTIME),"node",str(engine/CLI),"render",REF,"-o",str(dest),"--fps","30","--scale","1","--quality","high","--workers","2","--capture","beginframe","--muted","--frames","0-60","--no-cache"]
 # Deliberately do not forward GitHub tokens, authentication, or workflow inputs.
 env={k:os.environ[k] for k in ("PATH","HOME","LANG","LC_ALL","TZ") if k in os.environ}
 env.update(DOT_CHROMIUM_ARCHIVE=str(chrome),DOT_CHROMIUM_CACHE=str(cache),TZ="Asia/Amman")
 if os.getuid()==0:raise ValueError("refusing root browser execution; native sandbox required")
 # Inspect the same pinned renderer's actual argument factory, without starting a browser.
 browser=engine/"tools/givemotion/package/src/browser.js"
 cmd=["node","--input-type=module","-e",f"import {{chromeArgs}} from {json.dumps(browser.as_uri())}; console.log(JSON.stringify(chromeArgs({{kind:'shell',beginFrame:true,gl:'swiftshader',scale:1}})));"]
 planned=json.loads(subprocess.check_output(cmd,env=env,text=True,timeout=30))
 planned_bad=sorted({a.split("=",1)[0] for a in planned if a.startswith("--")}&DISABLING_FLAGS)
 if planned_bad:raise ValueError("planned browser args disable native sandbox")
 t=time.monotonic();seen={};code=None;chromium=(cache/"chromium").resolve()
 try:
  with log.open("wb") as f:
   proc=subprocess.Popen(args,cwd=source,env=env,stdout=f,stderr=subprocess.STDOUT)
   while proc.poll() is None:
    sandbox_sample(proc.pid,chromium,seen)
    if time.monotonic()-t>180:
     proc.terminate();proc.wait(timeout=10);raise TimeoutError("render exceeded allowed benchmark time")
    time.sleep(.05)
   code=proc.returncode
 finally:
  entries=list(seen.values())
  disabled=sorted({a for row in entries for a in row["sandbox_disabling_flags"]})
  active=[row for row in entries if row["role"]=="renderer" and row["kernel"].get("NoNewPrivs")=="1" and row["kernel"].get("Seccomp")=="2"]
  report={"uid":os.getuid(),"planned_runtime_sandbox_disabling_flags":planned_bad,"observed_runtime_sandbox_disabling_flags":disabled,"observed_browser_processes":entries,"chromium_browser_observed":any(x["role"]=="browser" and x["identity"]=="kernel_exe" for x in entries),"renderer_kernel_sandbox_observed":bool(active),"render_exit_code":code,"sandbox_security_settings_modified":False,"scope":"same pinned native Chromium, own-process read-only command and kernel observations"}
  report["pass"]=code==0 and not disabled and report["chromium_browser_observed"] and report["renderer_kernel_sandbox_observed"]
  dump(sandbox_report,report)
 if code!=0:raise ValueError("native Chromium render failed; see render.log and sandbox evidence; no sandbox retry")
 if not report["pass"]:raise ValueError("native sandbox operation not verified; hold this output, no retry")
 if not dest.is_file():raise ValueError("render produced no file")
 return round(time.monotonic()-t,3)
def main():
 env=os.environ
 if (env.get("GITHUB_REPOSITORY"),env.get("GITHUB_REF"),env.get("GITHUB_EVENT_NAME"))!=(REPO,"refs/heads/main","workflow_dispatch"):raise SystemExit("This renderer is reserved for manually dispatched public Dot main")
 if env.get("RUNNER_ENVIRONMENT")!="github-hosted":raise SystemExit("Use standard GitHub-hosted runner only")
 repo=Path(env["GITHUB_WORKSPACE"]).resolve();source=repo/SOURCE
 out=Path(env["RUNNER_TEMP"])/"dot-reference-proof";out.mkdir(parents=False,exist_ok=False)
 work=Path(env["RUNNER_TEMP"])/"dot-pinned-chromium";work.mkdir()
 sha_commit=env["GITHUB_SHA"];run_id=env["GITHUB_RUN_ID"];attempt=env["GITHUB_RUN_ATTEMPT"]
 if not re.fullmatch(r"[0-9a-f]{40}",sha_commit) or not run_id.isdigit() or not attempt.isdigit():raise SystemExit("invalid run provenance")
 receipt={"schema_version":1,"scope":"canonical_github_reference_render_only","status":"FAIL","repository":REPO,"source_commit":sha_commit,"run_id":run_id,"run_attempt":attempt,"run_url":"https://github.com/"+REPO+"/actions/runs/"+run_id,"reference":"oven-034","publish":False,"muse_adoption_verified":False,"strict_dot_environment_match":False}
 t=time.monotonic()
 try:
  if subprocess.check_output(["git","rev-parse","HEAD"],cwd=repo,text=True).strip()!=sha_commit:raise ValueError("checked out SHA differs from dispatch SHA")
  lock,sr=source_verify(source,repo/BOOTSTRAP);dump(out/"source-verification.json",sr)
  v=versions(lock);dump(out/"runner-versions.json",v)
  receipt["visual_host_match"]=v["strict_dot_visual_host_match"]
  receipt["environment_drift"]=v["drift"]
  receipt["strict_dot_environment_match"]=False
  # A separate hosted visual benchmark may use its standard FFmpeg/font environment.
  # Never treat the result as a passing full Dot or Muse adoption lock.
  chrome=work/"chromium-141.0.0.tgz"
  dl=time.monotonic();download_chromium(chrome);receipt["runtime_download_seconds"]=round(time.monotonic()-dl,3)
  cache=work/"unpacked";video=out/"oven-reference.mp4"
  receipt["render_seconds"]=render(source,chrome,cache,video,out/"render.log",out/"sandbox-proof.json")
  receipt["native_sandbox_verified"]=json.loads((out/"sandbox-proof.json").read_text())["pass"]
  info,rec=probe(video);dump(out/"ffprobe.json",info);receipt["output"]=rec
  receipt["output"]["framehash_sha256"]=framehash(video,out/"framehash.sha256")
  receipt["chromium"]=first([str(cache/"chromium"),"--version"])
  if "141.0.7390.0" not in receipt["chromium"]:raise ValueError("Chromium runtime version mismatch")
  # Second independent render: no cache and same inputs on same host.
  repeat=work/"repeat.mp4";receipt["repeat_render_seconds"]=render(source,chrome,cache,repeat,out/"repeat-render.log",out/"repeat-sandbox-proof.json")
  _,rep=probe(repeat);receipt["repeat_output_sha256"]=rep["sha256"]
  repeat_hash=framehash(repeat,out/"repeat-framehash.sha256")
  receipt["repeat_framehash_sha256"]=repeat_hash
  receipt["repeat_bit_identical"]=rec["sha256"]==rep["sha256"]
  receipt["repeat_decoded_framehash_equal"]=receipt["output"]["framehash_sha256"]==repeat_hash
  if not receipt["repeat_decoded_framehash_equal"]:raise ValueError("same-run decoded reference frames differ")
  receipt["status"]="PASS"
 except Exception as e:
  receipt["error_type"]=type(e).__name__;receipt["error"]=str(e)[:300]
  raise
 finally:
  receipt["total_seconds"]=round(time.monotonic()-t,3)
  dump(out/"receipt.json",receipt)
  print(json.dumps(receipt,ensure_ascii=False,indent=2))
if __name__=="__main__":main()

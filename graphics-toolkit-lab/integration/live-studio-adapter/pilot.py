"""Opt-in reference-only live studio adapter (no production registration)."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time

LAB=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB/"integration/receipt-planning-lab"))
from receipt_adapter import ProofStore, request_key
from shot_cache import probe, stable
from source_guard import (COMMIT, MANIFEST_SHA, LOCK_SHA, HOST, root_dir, load_manifest, inspect_tree,
                          read_source_file, runtime_inventory, copy_exact_source,
                          copy_exact_runtime, verify_host, sha_bytes)

# Historical benchmark predates this exact-source guard. It remains historical only.
GOLDEN="b96a9ef691b9aeecfc96c49dbe0d325fed7209882668506df9fc4854fc87ae1b"
# Existing Givemotion high-quality silent raw reference (not final CRF18 reel).
SPEC={"width":1080,"height":1920,"fps":30,"frames":60,"codec":"h264",
      "pix_fmt":"yuv420p","crf":14,"preset":"medium","stage":"fixture"}

def sha(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()

def require(ok,msg):
    if not ok:raise ValueError(msg)

def execute(starter,runtime,work,*,run=subprocess.run):
    starter=root_dir(starter);runtime=root_dir(runtime)
    work=Path(work).absolute()
    require(work.parent==Path("/tmp") and work.parent.resolve()==Path("/tmp") and not work.exists(),"new direct /tmp work directory required")
    require(os.getuid()!=0,"refuse root browser invocation")
    # Require the exact publicly reviewed whole source closure and all runtime
    # bytes before creating any destination or invoking any studio command.
    manifest=load_manifest()
    rows={r["path"]:r for r in manifest["entries"]}
    try:
        lock_bytes=read_source_file(starter,rows["LOCK.json"])
    except (ValueError,OSError) as exc:
        raise ValueError("unrecognized pinned studio lock") from exc
    require(sha_bytes(lock_bytes)==LOCK_SHA,"unrecognized pinned studio lock")
    inspect_tree(starter,manifest["entries"])
    lock=json.loads(lock_bytes)
    for scope,prefix in (("starter",""),("engine","engine_snapshot/")):
        for name,h in lock[scope].items():
            require(prefix+name in rows and rows[prefix+name]["sha256"]==h,
                    "locked source byte mismatch against whole-source manifest")
    runtime_lock="engine_snapshot/tools/renderer-runtime/sha256sums.txt"
    lock_text=read_source_file(starter,rows[runtime_lock]).decode("ascii")
    runtime_inventory(runtime,lock_text)
    host=verify_host()
    work.mkdir(mode=0o700)
    source=work/"starter";browser=work/"runtime"
    source_files=copy_exact_source(starter,source,manifest)
    runtime_files=["runtime/"+name for name in copy_exact_runtime(runtime,browser,lock_text)]
    # Pin runtime environment observations independently of starter's version checks.
    home=work/"home";home.mkdir()
    env={"PATH":os.environ["PATH"],"HOME":str(home),"LANG":"C.UTF-8","TZ":"Asia/Amman",
         "PYTHONDONTWRITEBYTECODE":"1","PYTHONNOUSERSITE":"1","DOT_CHROMIUM_CACHE":str(browser),
         "DOT_CHROMIUM_ARCHIVE":str(work/"no-unpinned-download.tgz"),
         "HF_HUB_OFFLINE":"1","HF_HUB_DISABLE_TELEMETRY":"1","GIVEMOTION_NO_SKILL_NOTE":"1"}
    # Never supply or inherit no-sandbox, network/proxy, credential or custom engine flags.
    def guard_private():
        require(verify_host()==host,"trusted host tool path changed")
        inspect_tree(source,manifest["entries"])
        runtime_inventory(browser,lock_text,allow_tar=False,allow_generated_empty=True)

    def tool(cmd, log):
        guard_private()
        start=time.monotonic()
        with (work/log).open("wb") as f:
            result=run(cmd,cwd=source,env=env,stdout=f,stderr=subprocess.STDOUT,timeout=180)
        require(result.returncode==0,"existing studio command failed; inspect private local log; no retry")
        return time.monotonic()-start
    # fc-match is itself pinned above; validate font before invoking studio.
    require(verify_host()==host,"trusted host tool path changed")
    font=Path(subprocess.check_output([host["fc-match"],"-f","%{file}","Arial:style=Bold"],env=env,text=True).strip()).resolve(strict=True)
    require(font.is_file() and sha(font)==lock["versions"]["arial_bold_sha"],"font pin mismatch")
    pin_seconds=tool([host["python"],"-B","studio.py","check"],"studio-check.log")
    node=Path(host["node"])
    observed={"node_sha":sha(node),"python_sha":sha(Path(sys.executable).resolve()),
              "font_sha":sha(font),"lock_sha":LOCK_SHA,"whole_source_manifest_sha":MANIFEST_SHA,
              "source_commit":COMMIT,"trusted_host_tool_sha256":HOST,"capture":"beginframe",
              "reference":"oven","range":"0-60","quality":"high","workers":2,
              "no_sandbox_flag_supplied":False,"scope":"same immutable trusted local runtime only"}
    (work/"observed-runtime.json").write_bytes(stable(observed))
    runtime_files.append("observed-runtime.json")
    deps=["starter/"+name for name in source_files]
    # These reviewed original lab modules are fixed for this process.
    closure=hashlib.sha256(stable({"source_files":deps,"runtime_files":runtime_files,
                                   "pilot_sha":sha(Path(__file__)),
                                   "guard_sha":sha(LAB/"integration/live-studio-adapter/source_guard.py"),
                                   "whole_source_manifest_sha":MANIFEST_SHA,
                                   "adapter_sha":sha(LAB/"integration/receipt-planning-lab/receipt_adapter.py"),
                                   "cache_sha":sha(LAB/"performance/shot_cache.py")})).hexdigest()
    qualifiers={"renderer":"primary","clock_mode":"absolute","frame_origin":0,
                "seed":0,"scene_state_sha256":sha(source/"oven-director-v3.html"),
                "closure_evidence_sha256":closure,"timing_evidence_sha256":LOCK_SHA,
                "independent_local_clock":False}
    def key():
        guard_private()
        require(sha(node)==observed["node_sha"] and sha(font)==observed["font_sha"],
                "observed local runtime changed")
        return request_key(work,dependencies=deps,runtime_files=runtime_files,spec=SPEC,
                           qualifiers=qualifiers,declared_complete=True)
    for name in ("cache","proofs"):(work/name).mkdir()
    store=ProofStore(work/"cache",work/"proofs")
    renders=[]
    def render(path):
        renders.append(tool([host["python"],"-B","studio.py","reference","oven","cache-cold"],"studio-reference.log"))
        job=source/"jobs/cache-cold";raw=job/"raw.mp4"
        receipt=json.loads((job/"receipt.json").read_text())
        require(receipt["status"]=="REFERENCE_REPRODUCTION_ONLY" and receipt["publish"] is False,
                "unexpected studio receipt")
        require(receipt["sha256"]==sha(raw)==GOLDEN and receipt["frame_count"]==60,"reference bytes differ; HOLD")
        require(probe(raw,SPEC)["frames"]==60,"reference frame contract failed")
        # Same bytes imply packet and decoded content identity with prior pinned reference.
        shutil.copyfile(raw,path)
    cold=store.resolve(key,render)
    require(cold["state"]=="RENDERED_AND_VERIFIED","unexpected cold result")
    hit=store.resolve(key,render)
    require(hit["state"]=="VERIFIED_CACHE" and cold["proof"]==hit["proof"] and len(renders)==1,
            "warm exact receipt replay failed")
    require(hit["proof"]["output_sha256"]==GOLDEN,"warm bytes differ")
    # Run the unchanged engine visual gate on both byte-identical clips. A
    # 2-second reference cannot satisfy the full-duration pulse metric.
    engine=source/"engine_snapshot";qenv={**env,"PYTHONPATH":str(engine)}
    qas={}
    for label,video in (("cold",source/"jobs/cache-cold/raw.mp4"),
                        ("warm",work/"cache"/hit["proof"]["key"]/"shot.mp4")):
        guard_private()
        report=work/(label+"-qa.json")
        with (work/(label+"-qa.log")).open("wb") as log:
            result=run([host["python"],"-B",str(engine/"qa/preview_gate.py"),str(video),
                        "--required-fps","30","--report",str(report)],cwd=engine,env=qenv,
                       stdout=log,stderr=subprocess.STDOUT,timeout=60)
        j=json.loads(report.read_text())
        qas[label]={"exit_code":result.returncode,"pass":j.get("pass"),
                    "required_cadence_pass":j["cadence"]["pass"],
                    "metric_pass":{k:v["pass"] for k,v in j["metrics"].items()},
                    "pulse_defects":j["metrics"]["pulse"]["defects"]}
    require(qas["cold"]==qas["warm"],"engine visual gate outcome changed")
    require(qas["cold"]["required_cadence_pass"],"reference cadence gate failed")
    return {"scope":"REFERENCE_ONLY_NOT_A_REEL","status":"PASS_COLD_AND_VERIFIED_HIT",
            "production_ready":False,"publish":False,"reference":"oven","expected_sha256":GOLDEN,
            "whole_source_manifest_sha256":MANIFEST_SHA,"source_commit":COMMIT,
            "actual_sha256":hit["proof"]["output_sha256"],"metadata":hit["proof"]["metadata"],
            "bytes":hit["proof"]["bytes"],"actual_studio_render_calls":len(renders),
            "studio_lock_check_seconds":pin_seconds,"cold_render_seconds":renders[0],
            "cold_total_seconds":cold["seconds"],"warm_verified_seconds":hit["seconds"],
            "cold_recipe":"reference oven native 0-60 high CRF14, medium, 2 workers",
            "identity":"exact MP4 bytes; therefore packets/decoded pixels identical to pinned reference",
            "existing_engine_visual_gate":qas,"full_reel_gate":"HOLD_REFERENCE_DURATION"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--starter",required=True);p.add_argument("--runtime",required=True);p.add_argument("--work",required=True)
    a=p.parse_args()
    try:
        print(json.dumps(execute(a.starter,a.runtime,a.work),indent=2))
    except (ValueError,OSError,subprocess.SubprocessError) as e:
        print(json.dumps({"status":"HOLD","reason":str(e),"publish":False,"production_ready":False},indent=2))
        raise SystemExit(1)

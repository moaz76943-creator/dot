"""Trusted exact-export auditor: fixed clean test invocations only, no publication."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

from release_preflight import (RUNNER, PROOF_SCHEMA, SHA256, blob, canonical, closure_from_runner,
                               committed_manifest, git_env, read_regular, require, safe_path, sha,
                               valid_hex, verify_export, verify_raw_report, verify_release)


def export_public(repo,manifest,root):
    """Fresh trusted temporary directory, exact regular blobs; no archive scripts/filters."""
    root=Path(root).resolve(strict=True)
    require(not any(root.iterdir()),"clean export directory is not empty")
    with subprocess.Popen(["git","-C",str(Path(repo).resolve(strict=True)),"cat-file","--batch"],
                          env=git_env(),stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE) as p:
        try:
            for row in manifest["entries"]:
                rel=safe_path(row["path"])
                p.stdin.write(row["blob"].encode()+b"\n");p.stdin.flush()
                header=p.stdout.readline().decode("ascii").strip().split()
                require(header==[row["blob"],"blob",str(row["size"])],"local export blob missing")
                data=p.stdout.read(row["size"])
                require(len(data)==row["size"] and p.stdout.read(1)==b"\n"
                        and blob(data)==row["blob"] and sha(data)==row["sha256"],"export bytes differ")
                dest=root/rel;dest.parent.mkdir(parents=True,exist_ok=True)
                with dest.open("xb") as f:f.write(data)
                dest.chmod(int(row["mode"][-3:],8))
            p.stdin.close();require(p.wait(timeout=30)==0,"local export cat-file failed")
        except BaseException:
            p.kill();p.wait();raise


def clean_env():
    return {"PATH":os.environ.get("PATH","/usr/bin:/bin"),"LANG":"C.UTF-8","TZ":"Asia/Amman",
            "PYTHONDONTWRITEBYTECODE":"1","PYTHONNOUSERSITE":"1","OMP_NUM_THREADS":"1","OPENBLAS_NUM_THREADS":"1"}


def fixed_clean_run(root,native,*,run=subprocess.run):
    argv=[str(Path(sys.executable).resolve(strict=True)),"-B",RUNNER]
    if native:argv.append("--native")
    p=run(argv,cwd=root,env=clean_env(),stdout=subprocess.PIPE,stderr=subprocess.PIPE,
          timeout=600,check=False)
    require(p.returncode==0,"exact clean check subprocess failed")
    require(type(p.stdout) is bytes,"raw clean report bytes required")
    return p.stdout


def trust_pins(manifest,trusted_snapshot_sha256,trusted_runner_sha256):
    require(valid_hex(trusted_snapshot_sha256,SHA256) and trusted_snapshot_sha256==manifest["snapshot_sha256"],
            "unreviewed public snapshot refused")
    refs={r["path"]:r["sha256"] for r in manifest["entries"]}
    require(valid_hex(trusted_runner_sha256,SHA256) and refs.get(RUNNER)==trusted_runner_sha256,
            "unreviewed fixed runner refused")


def audit(repo,commit,*,trusted_snapshot_sha256,trusted_runner_sha256,output_dir):
    """Invoke only a separately reviewed exact snapshot/runner, not arbitrary manifest commands."""
    started=time.monotonic()
    manifest=committed_manifest(repo,commit)
    trust_pins(manifest,trusted_snapshot_sha256,trusted_runner_sha256)
    out=Path(output_dir).absolute()
    require(not out.exists() and out.parent.resolve(strict=True)==out.parent and out.parent.is_dir(),
            "new output directory with regular local parent required")
    out.mkdir(mode=0o700)
    with tempfile.TemporaryDirectory(prefix="dot-exact-public-") as work:
        root=Path(work).resolve()
        export_public(repo,manifest,root)
        before=verify_export(root,manifest)
        runner,_=read_regular(root,RUNNER)
        closure=closure_from_runner(runner)
        available={r["path"] for r in manifest["entries"]}
        require(set(closure["required"])<=available,"export misses fixed/protected or staged dependency")
        default=fixed_clean_run(root,False)
        verify_raw_report(default,closure["default_checks"],closure["default_inputs"],manifest,False)
        verify_export(root,manifest)
        native=fixed_clean_run(root,True)
        verify_raw_report(native,closure["native_checks"],closure["native_inputs"],manifest,True)
        after=verify_export(root,manifest)
        envelope=canonical({"schema":PROOF_SCHEMA,"scope":"EXACT_PUBLIC_CLEAN_EXPORT",
            "source_commit":commit,"snapshot_sha256":manifest["snapshot_sha256"],
            "before_snapshot_sha256":before["snapshot_sha256"],"after_snapshot_sha256":after["snapshot_sha256"],
            "clean_export":True,"all_files_unchanged":True,"extra_files_after":0,
            "default_report_sha256":sha(default),"native_report_sha256":sha(native)})
        # Bind to digest independently computed by this trusted auditor from actual subprocess outputs.
        verified=verify_release(manifest=manifest,committed=manifest,clean_root=root,
                                proof_bytes=envelope,default_bytes=default,native_bytes=native,
                                trusted_proof_sha256=sha(envelope))
        files={"public-manifest.json":canonical(manifest),"default-report.json":default,
               "native-report.json":native,"clean-proof.json":envelope}
        for name,data in files.items():
            with (out/name).open("xb") as f:f.write(data)
        summary=dict(verified,default_checks=len(closure["default_checks"]),
                     native_checks=len(closure["native_checks"]),public_files=len(available),
                     audited_file_sha256={name:sha(data) for name,data in files.items()},
                     elapsed_seconds=time.monotonic()-started)
        with (out/"audit-summary.json").open("x") as f:json.dump(summary,f,indent=2);f.write("\n")
        return summary


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo",required=True,type=Path)
    p.add_argument("--commit",required=True)
    p.add_argument("--trusted-snapshot-sha256",required=True)
    p.add_argument("--trusted-runner-sha256",required=True)
    p.add_argument("--output-dir",required=True,type=Path)
    args=p.parse_args()
    summary=audit(args.repo,args.commit,trusted_snapshot_sha256=args.trusted_snapshot_sha256,
                  trusted_runner_sha256=args.trusted_runner_sha256,output_dir=args.output_dir)
    print(json.dumps(summary,indent=2))


if __name__=="__main__":main()

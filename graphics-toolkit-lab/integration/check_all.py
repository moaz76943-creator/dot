"""Fail-closed local lab check runner; no installs, remote calls or production renders."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
TIMEOUT = 180


@dataclass(frozen=True)
class Check:
    name: str
    cwd: str
    executable: str
    args: tuple[str, ...]
    files: tuple[str, ...]
    integrity: bool = False
    native: bool = False
    isolated: bool = False


CHECKS = (
    Check("vendor-integrity", "vendor", "python", ("verify_vendor.py",),
          ("verify_vendor.py","tools_manifest.json"), integrity=True),
    Check("upstream-integrity", "upstream-audit", "python", ("verify_upstream.py",),
          ("verify_upstream.py","MANIFEST.json"), integrity=True),
    Check("quarantine-next-identity", "upstream-audit/quarantine-next", "python",
          ("verify_quarantine.py",), ("verify_quarantine.py","MANIFEST.json"), integrity=True),
    Check("lottie-quarantine-identity", "upstream-audit/quarantine-effects", "python",
          ("verify_quarantine.py",), ("verify_quarantine.py","MANIFEST.json"), integrity=True),
    Check("filament-quarantine-identity", "upstream-audit/quarantine-pbr", "python",
          ("verify_quarantine.py",), ("verify_quarantine.py","MANIFEST.json",
           "filament/LICENSE","filament/shaders/src/common_defines.glsl",
           "filament/shaders/src/common_math.glsl","filament/shaders/src/common_shading.fs",
           "filament/shaders/src/surface_material.fs","filament/shaders/src/surface_brdf.fs",
           "filament/shaders/src/surface_lighting.fs","filament/shaders/src/surface_shading_model_standard.fs",
           "filament/shaders/src/surface_light_indirect.fs"), integrity=True),
    Check("camera-evidence-pair-digest", "core/camera-visual-lab", "digest",
          ("91892b20883af58e8b9fc497d603cb11a2d39137f614bbc694b495f8742c5b19",
           "6d415a35116cc7e274e002538fb763619b8eb1d53971c5018018d6d192136a40",
           "cdea09f6ea02403a660c231a104005cbb0f313a084ceecb2a98b4bd0159b414f"),
          ("evidence/PAIR-SHA256SUMS","evidence/planned-60.png","evidence/fixed-60.png"), integrity=True),
    Check("material-evidence-pair-digest", "core/material-surface-lab", "digest",
          ("56b81b209b1bee126d76fdb5a0fdea6bf21a941e2a2bf54b458843176e6d3797",
           "18ef75bd1db9e89c5303483616ab2ebdcf5a6a3f69a72c26e4da515d82d797d4"),
          ("evidence/compare-45.png","evidence/measurements.json"), integrity=True),
    Check("material-bc-d-evidence-digest", "core/material-surface-lab", "digest",
          ("fc06a28352f023c4e2ac801c98cd7f307b3e3766a6c093334677c133f7f026c5",
           "7fb1171760d31225d902a75ad45dd4f1a88d1bcbe168a7785a0fc7df1bf64159",
           "531076405e23c6deb1091cf8e6e844fe6e22f91d9c0d2ddcd1c27e563393a1fe",
           "997bf12ce1594fb77fe7bb4c79ead1cf542229bd8e28e4130b59ef4ed03b833e"),
          ("evidence/corrected-B-C-45.png","evidence/corrected-measurements.json",
           "evidence/refined-59.png","evidence/refined-measurements.json"), integrity=True),
    Check("pbr-source-evidence-digest", "core/pbr-studio-lab", "digest",
          ("79172702cb44dbe2a8bd1500a605112a639b2c366fa8f990f3a8f264df3cec38",
           "717a6e1c676a81e1b44274501e4e49f83985cc9dce672fb30d056c03cba12763",
           "8cc15fa00ab7677759771fd8b24a7eb8bdbc99205a40b205608e09d156c165dd",
           "570b6d4a1c704b2636bcde2fc43cbea051780ea1f767e18f1db7c2b7975f640b"),
          ("presets.mjs","presets.test.mjs","evidence/compare-59.png","evidence/measurements.json"), integrity=True),
    Check("rig-motion-evidence-digest", "core/rig-motion-lab", "digest",
          ("1de5a7e13eb311c5a07cd24fa4caaa3db4fea584aac7c980d616d723d7e6ea7d",
           "4f753c79a39943375d279c9ab70b69a85110bd5da10cb121812a39f4293274da"),
          ("evidence/measurements.json","evidence/three-pose-strip.png"), integrity=True),
    Check("rig-detail-evidence-digest", "core/rig-detail-lab", "digest",
          ("5c494c60fa3aa9fb7cd078cf1b9f56faff60e80bcc30fe0c9dabd3c5d5667e48",
           "83bf9650661350eb2638fdaefa34060c7d1718cb435aee1cb9a1165deb683613",
           "dcb25bb3ad1df5926dbc143b424cd45678080ca72a815e7bd5c761ca262f81b7",
           "9eca7a4724b331fbf79ef0d70a936561bfee5da6c651724cbdd2885da2347fe9"),
          ("evidence/projection.json","evidence/sheet-review.jpg",
           "evidence/refined-projection.json","evidence/refined-review.jpg"), integrity=True),
    Check("live-studio-historical-benchmark-digest", "integration/live-studio-adapter", "digest",
          ("a942006e5bbebf06e418a3c37d8bfd3ad4a6d6ca5208426e2dfebaf78841452c",
           "241b340e9f81b09c540f5973229c4ee45b794ccfacb85a3aef697b1a3bbb3509"),
          ("benchmark.json","historical-pilot-identity.json"), integrity=True),
    Check("live-studio-hardened-source-digest", "integration/live-studio-adapter", "digest",
          ("3928518d639f0ee0f15c4b5d66d404896bf7a78c77907137ff66c82154867bad",
           "fa201f3076dffae06ea3e23466e1595eef61bbac0281438d3f5acc8f020eaa29",
           "1aceee1f6ebf204942fc38308c59fd01cc602ad1dbbac56169ff9101d4194a58",
           "a5096b43c8e6beb596414d3768bbd68f8e7cd9a0e903aa4203d7eb6eed3e3901",
           "1b7ea7cbd57873b9cbefe70e9daf081813ab7476a4eac401ecbe752366795b8a",
           "c0b5e5e05e5ce9f50eff61e73342ad992af74644733216b932a8fa9780d004d2",
           "7f4356bfd4661e42883735c4a026ed25dd5c4d9359bad3c4eec0866182982da6"),
          ("pilot.py","test_pilot.py","source_guard.py","trusted-source-manifest.json",
           "derive_trusted_manifest.py","preexecution-verification.json","trust-tests.txt"), integrity=True),
    Check("studio-camera-compact-digest", "integration/studio-camera-pilot", "digest",
          ("82418777596cc7375a54258cc4bf4bbdadb955a7f221fa6bcf95961de9ca9094",
           "03299cccad7ce31f97e5781d86d90a1e20d57ca7ed97e6f779357698d4120032",
           "770c1635756a6fd1103c173a81b61cca88ebff87e7af2203e3fb584d405aa187",
           "ec48ca747f12332025f8a78ae4493bffd7b16f7446d4c8768d749902c11b9a6b",
           "6426fbcfb4a61d4afc87cee45b00ad341184e0b603b6580621f1dfbe0858da35",
           "f37c45f44d91fb9ff03edcdb46a75b631e04987b2aaf6f711e408290f3617297",
           "2b453c419a0bbc1c662f05c0a8eb8957516a70460e176d0e3789fbcd333f205f"),
          ("evidence.json","pilot.mjs","pilot.test.mjs","evidence/SHA256SUMS",
           "evidence/baseline-59-mask.png","evidence/candidate-59-mask.png","evidence/candidate-59.png"), integrity=True),
    Check("studio-camera-source-lock", "integration/studio-camera-pilot", "python",
          ("verify_source_lock.py",), ("verify_source_lock.py","evidence.json"), integrity=True),
    Check("historical-v8-clean-proof-digest", "integration/release-clean-proof", "digest",
          ("607c066c770961592b83c9d5408fe38452a4b60415799c9bb306f68b06afe69a",),
          ("3958061-proof.json",), integrity=True),
    Check("historical-v9-clean-proof-digest", "integration/release-clean-proof", "digest",
          ("fde32816c7cd1670f215d7e403d6fe5eca0e02abeb290649d8b1e60307ebdd83",),
          ("b7c31a2-proof.json",), integrity=True),
    Check("title-contrast-evidence-digest", "integration/title-contrast-lab", "digest",
          ("06041df795de995e21f14d3504929f024b6229e0bdbb61bb35b00fcefbc84b72",
           "2803c9467341014623166b60fae783b2e89a0c2d48d4fd65caf2c12280d889d0",
           "7ec9419b353e9f7a1d6956cb487c28c3f7e20c9122094232187188f07a35b540",
           "05031caaa8521450012bb9f3a0e7152b17b3fd66aa753c9acfd51284af38e0b8",
           "4195a5dada2ec9c56472638c834ad9664326429811345dcb9368eebce015e8c5"),
          ("title_contrast.py","test_title_contrast.py","evidence/c011-adjacent-proxy.json",
           "evidence/representative-results.json","evidence/test-results.txt"), integrity=True),
    Check("traffic-plan-evidence-digest", "integration/traffic-candidate", "digest",
          ("bfa8d219e25acc14f880c4e4ce664239eb7e80519df77ea1a9f37d32c7e0a1c4",
           "c789931a59a8cb593334705a995155ea95a6a46429ef73905479bdd7a73853ea",
           "468d217724d355651c486402243ac53682bf006dd16ebad76e897e4a596b9801",
           "6cde9ab3e655abf6700247ad3723446b08beb9d798732688322caa10621874c4",
           "6fe43dfc54ccc7135fed279c44860b0f331ac5ee1b030b69b874414224e2ca08",
           "80dfe10d22ca5db2c01ca9d58bfa4fe29d0d273150a85baedfceb3ce1e163cdc",
           "2bdde001f6a979eef40c2e7964eaa46e6f5d9c6af72f7fbaf8da2d35e466d284"),
          ("scene-state.mjs","scene-state.test.mjs","fixture-evidence.json","narration-plan.json",
           "storyboard-structure.json","structure-proof.json","test-results.txt"), integrity=True),
    Check("vendor-negative", "vendor", "python", ("-m","unittest","-v","test_verify_vendor"),
          ("verify_vendor.py","test_verify_vendor.py","tools_manifest.json")),
    Check("upstream-negative", "upstream-audit", "python", ("-m","unittest","-v","test_verify_upstream"),
          ("verify_upstream.py","test_verify_upstream.py","MANIFEST.json")),
    Check("quarantine-next-negative", "upstream-audit/quarantine-next", "python",
          ("-m","unittest","-v","test_verify_quarantine"), ("verify_quarantine.py","test_verify_quarantine.py","MANIFEST.json")),
    Check("lottie-quarantine-negative", "upstream-audit/quarantine-effects", "python",
          ("-m","unittest","-v","test_verify_quarantine"), ("verify_quarantine.py","test_verify_quarantine.py","MANIFEST.json")),
    Check("filament-quarantine-negative", "upstream-audit/quarantine-pbr", "python",
          ("-m","unittest","-v","test_verify_quarantine"),
          ("verify_quarantine.py","test_verify_quarantine.py","MANIFEST.json")),
    Check("core-timing", "core", "node", ("--test","tests/timing.test.mjs"),
          ("tests/timing.test.mjs","src/timing.mjs","src/studio.mjs")),
    Check("liquid-state", "core/effects-lab", "node", ("--test","state.test.mjs"),
          ("state.test.mjs","state.mjs","liquid.mjs")),
    Check("path-math", "core/path-lab", "node", ("--test","path.test.mjs"),
          ("path.test.mjs","path.mjs")),
    Check("path-visual", "core/path-visual-lab", "node", ("--test","flow.test.mjs"),
          ("flow.test.mjs","flow-state.mjs","flow-visual.mjs")),
    Check("camera-math", "core/camera-lab", "node", ("--test","camera.test.mjs"),
          ("camera.test.mjs","camera.mjs")),
    Check("camera-review", "core/camera-lab", "node", ("--test","review.test.mjs"),
          ("review.test.mjs","camera.mjs")),
    Check("glass-material", "core/glass-realism-lab", "node", ("--test","glass.test.mjs"),
          ("glass.test.mjs","glass.mjs")),
    Check("glass-refined", "core/glass-realism-lab", "node", ("--test","refined-glass.test.mjs"),
          ("refined-glass.test.mjs","refined-glass.mjs","glass.mjs")),
    Check("material-surface", "core/material-surface-lab", "node",
          ("--test","surface.test.mjs","corrected-surface.test.mjs"),
          ("surface.test.mjs","corrected-surface.test.mjs","surface.mjs","products.mjs","corrected-surface.mjs")),
    Check("material-framing", "core/material-surface-lab", "node",
          ("--test","framing.test.mjs"),
          ("framing.test.mjs","framing.mjs","products.mjs","refined-surface.mjs")),
    Check("composition-math", "core/composition-lab", "node", ("--test","composition.test.mjs"),
          ("composition.test.mjs","composition.mjs")),
    Check("pbr-presets", "core/pbr-studio-lab", "node", ("--test","presets.test.mjs"),
          ("presets.test.mjs","presets.mjs")),
    Check("rig-motion", "core/rig-motion-lab", "node", ("--test","rig.test.mjs"),
          ("rig.test.mjs","kinematics.mjs","rig.mjs","camera.mjs")),
    Check("rig-detail", "core/rig-detail-lab", "node", ("--test","detail.test.mjs"),
          ("detail.test.mjs","detail.mjs")),
    Check("rig-refined-detail", "core/rig-detail-lab", "node", ("--test","refined-detail.test.mjs"),
          ("refined-detail.test.mjs","refined-detail.mjs","detail.mjs")),
    Check("performance-fixture", "performance", "python", ("-m","unittest","-v","test_performance"),
          ("test_performance.py","shot_cache.py","raw_pipe.py"), isolated=True),
    Check("mesh-preflight", "performance/mesh-preflight", "python",
          ("-m","unittest","-v","test_mesh_preflight"),
          ("mesh_preflight.py","test_mesh_preflight.py"), isolated=True),
    Check("scene-plan", "integration/scene-planner", "python",
          ("-m","unittest","-v","test_scene_planner"),
          ("scene_planner.py","test_scene_planner.py"), isolated=True),
    Check("work-budget", "integration/work-budget-lab", "python",
          ("-m","unittest","-v","test_work_budget"),
          ("work_budget.py","test_work_budget.py"), isolated=True),
    Check("receipt-planning", "integration/receipt-planning-lab", "python",
          ("-m","unittest","-v","test_receipt_adapter"),
          ("receipt_adapter.py","test_receipt_adapter.py"), isolated=True),
    Check("storyboard-structure", "integration/storyboard-lab", "python",
          ("-m","unittest","-v","test_storyboard"), ("storyboard.py","test_storyboard.py"), isolated=True),
    Check("hybrid-budget-dry-run-only", "integration/hybrid-inference-lab", "python",
          ("-m","unittest","-v","test_hybrid_budget"),
          ("hybrid_budget.py","test_hybrid_budget.py"), isolated=True),
    Check("live-studio-boundary", "integration/live-studio-adapter", "python",
          ("-m","unittest","-v","test_pilot"), ("pilot.py","test_pilot.py","source_guard.py","trusted-source-manifest.json"), isolated=True),
    Check("tool-selection", "integration/tool-selection-lab", "python",
          ("-m","unittest","-v","test_tool_selector"), ("tool_selector.py","test_tool_selector.py"), isolated=True),
    Check("studio-camera-unit", "integration/studio-camera-pilot", "node",
          ("--test","pilot.test.mjs"), ("pilot.test.mjs","evidence.json")),
    Check("title-contrast", "integration/title-contrast-lab", "python",
          ("-m","unittest","-v","test_title_contrast"), ("title_contrast.py","test_title_contrast.py"), isolated=True),
    Check("traffic-plan", "integration/traffic-candidate", "node",
          ("--test","scene-state.test.mjs"), ("scene-state.test.mjs","scene-state.mjs"), isolated=True),
    Check("release-preflight", "integration/release-preflight", "python",
          ("-m","unittest","-v","test_release_preflight"),
          ("release_preflight.py","audit_clean.py","test_release_preflight.py")),
    Check("runner-negative", "integration", "python", ("-m","unittest","-v","test_check_all"),
          ("check_all.py","test_check_all.py")),
    Check("native-segment-reuse", "performance/segment-reuse", "python",
          ("-m","unittest","-v","test_segment_reuse"),
          ("segment_reuse.py","test_segment_reuse.py"), native=True, isolated=True),
)
FIXED_INPUTS = ("integration/scene-contract.json",
                "core/realism-lab/evidence/measurements.json",
                "core/realism-lab-v2/evidence/measurements.json",
                "core/camera-visual-lab/adapter.mjs",
                "pbr-studio-demo.html","vendor/sources/three/build/three.module.js",
                "vendor/sources/three/build/three.core.js")
NATIVE_INPUTS = ("core/realism-lab/evidence/dot-realism-baseline.mp4",
                 "core/realism-lab/evidence/dot-realism-enhanced.mp4")
GENERATED_EVIDENCE = ("performance/benchmark.json","performance/mesh-preflight/benchmark.json",
                      "integration/scene-planner/benchmark.json","integration/work-budget-lab/benchmark.json",
                      "integration/receipt-planning-lab/benchmark.json",
                      "integration/hybrid-inference-lab/example-report.json")
NATIVE_EVIDENCE = ("performance/segment-reuse/benchmark.json",
                   "performance/segment-reuse/native-A-then-B.mp4")
PROTECTED_PRIOR = GENERATED_EVIDENCE + NATIVE_EVIDENCE + (
    "core/path-lab/evidence.json","core/path-lab/test-evidence.log",
    "core/path-visual-lab/evidence/three-frame-strip.png",
    "core/camera-lab/evidence.json","core/camera-lab/test-evidence.log",
    "integration/check-all-result.json","integration/check-all-native-result.json",
    "integration/check-all-isolated-result.json","integration/check-all-isolated-native-result.json",
    "integration/check-all-v3-result.json","integration/check-all-v3-native-result.json",
    "integration/check-all-v4-result.json","integration/check-all-v4-native-result.json",
    "integration/check-all-v5-result.json","integration/check-all-v5-native-result.json",
    "integration/check-all-v6-focused.json","integration/check-all-v6-result.json",
    "integration/check-all-v6-native-result.json",
    "core/composition-lab/evidence.json","core/composition-lab/test-evidence.log",
    "integration/storyboard-lab/fixture.json","integration/storyboard-lab/fixture-result.json",
    "integration/storyboard-lab/test-results.txt",
    "integration/check-all-v7-result.json","integration/check-all-v7-native-result.json",
    "integration/release-preflight/actual-snapshot-summary.json",
    "integration/release-preflight/actual-clean-audit-summary.json",
    "integration/release-preflight/actual-clean-proof-envelope.json",
    "integration/release-preflight/test-results.txt",
    "integration/check-all-v8-result.json","integration/check-all-v8-native-result.json",
    "integration/release-clean-proof/3958061-proof.json",
    "integration/live-studio-adapter/benchmark.json",
    "integration/tool-selection-lab/test-results.txt",
    "integration/studio-camera-pilot/test-results.txt",
    "integration/check-all-v9-result.json","integration/check-all-v9-native-result.json",
    "integration/release-clean-proof/b7c31a2-proof.json",
    "integration/live-studio-adapter/historical-pilot-identity.json",
    "integration/live-studio-adapter/preexecution-verification.json",
    "integration/live-studio-adapter/trust-tests.txt")


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def regular_local(root, relative):
    path = root / relative
    if any(part in ("", ".", "..") for part in Path(relative).parts) or Path(relative).is_absolute():
        raise ValueError("unsafe check input")
    resolved = path.resolve(strict=True)
    if not resolved.is_relative_to(root) or resolved != path or not path.is_file():
        raise ValueError(f"nonregular, nonlocal or symlink check input: {relative}")
    return path


def inventory(root, checks, native):
    names = set(FIXED_INPUTS) | set(PROTECTED_PRIOR)
    if native:
        names.update(NATIVE_INPUTS)
    for check in checks:
        for name in check.files:
            names.add(f"{check.cwd}/{name}")
    return {name:digest(regular_local(root,name)) for name in sorted(names)}


def stage_fixture(root, isolated_root, check):
    """Copy only fixed source closure; no existing benchmarks or media outputs."""
    names = [f"{check.cwd}/{name}" for name in check.files]
    if check.name == "scene-plan":
        names.extend(FIXED_INPUTS)
    if check.name == "receipt-planning":
        names.extend(("performance/shot_cache.py","performance/raw_pipe.py",
                      "integration/work-budget-lab/work_budget.py"))
    if check.name == "live-studio-boundary":
        names.extend(("integration/receipt-planning-lab/receipt_adapter.py",
                      "performance/shot_cache.py","integration/work-budget-lab/work_budget.py"))
    if check.native:
        names.extend(NATIVE_INPUTS)
    for name in names:
        src = regular_local(root, name)
        target = isolated_root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, target)
        if digest(src) != digest(target):
            raise ValueError(f"isolated copy mismatch: {name}")


def clean_env():
    # Do not inherit tokens, NODE_OPTIONS, Python path, or proxy variables.
    return {"PATH":os.environ.get("PATH","/usr/bin:/bin"),"LANG":"C.UTF-8","TZ":"Asia/Amman",
            "PYTHONDONTWRITEBYTECODE":"1","PYTHONNOUSERSITE":"1","OMP_NUM_THREADS":"1",
            "OPENBLAS_NUM_THREADS":"1"}


def executable(name):
    value = sys.executable if name == "python" else shutil.which(name)
    if not value:
        raise FileNotFoundError(name)
    return str(Path(value).resolve(strict=True))


def run_check(check, root, *, run=subprocess.run):
    start = time.monotonic()
    row = {"name":check.name,"status":"FAIL","exit_code":None}
    try:
        cwd = (root / check.cwd).resolve(strict=True)
        if not cwd.is_relative_to(root) or cwd != root / check.cwd or not cwd.is_dir():
            raise ValueError("nonlocal or linked check directory")
        for file in check.files:
            regular_local(root, f"{check.cwd}/{file}")
        if check.executable=="digest":
            # Fixed allowlisted relative paths and pinned hashes only; no manifest
            # supplied pathname is followed and no subprocess/renderer starts.
            if len(check.files)!=len(check.args) or any(not re.fullmatch(r"[0-9a-f]{64}",x) for x in check.args):
                raise ValueError("invalid pinned digest check")
            actual={f:digest(regular_local(root,f"{check.cwd}/{f}")) for f in check.files}
            if actual!=dict(zip(check.files,check.args)):
                raise ValueError("pinned evidence digest mismatch")
            row.update({"exit_code":0,"status":"PASS","digest_only":True,
                        "verified_sha256":actual,"output_tail":"digest identity only; no process executed"})
        else:
            command = [executable("nice"),"-n","15",executable(check.executable),*check.args]
            child = run(command, cwd=cwd, env=clean_env(), stdout=subprocess.PIPE,
                        stderr=subprocess.STDOUT, timeout=TIMEOUT, text=True, check=False)
            row.update({"exit_code":child.returncode,"output_tail":child.stdout[-4000:] if child.stdout else "",
                        "status":"PASS" if child.returncode == 0 else "FAIL"})
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        row["error"] = f"{type(exc).__name__}: {exc}"
    row["elapsed_seconds"] = round(time.monotonic()-start,6)
    return row


def execute(native=False):
    root = ROOT.resolve()
    chosen = [c for c in CHECKS if native or not c.native]
    report = {"scope":"LOCAL_LAB_ONLY: synthetic encoding and optional stream-copy native proof, no new native render",
              "native_segment_requested":native,"all_pass":False,"production_ready":False,
              "quarantine_execution":"NOT_ATTEMPTED","tracked_evidence_policy":"read-only; fixture outputs isolated in temporary tree","checks":[]}
    start = time.monotonic()
    try:
        report["input_sha256_before"] = inventory(root,chosen,native)
        contract = json.loads(regular_local(root,"integration/scene-contract.json").read_text())
        if contract["fps"] != 30 or contract["output"]["crf"] != 18 or contract["quality"]["music"] is not False:
            raise ValueError("unexpected baseline quality contract")
        integrity_pass = True
        with tempfile.TemporaryDirectory(prefix="dot-lab-check-") as temporary:
            isolated_root = Path(temporary).resolve()
            for check in chosen:
                if not check.integrity and not integrity_pass:
                    report["checks"].append({"name":check.name,"status":"HOLD_INTEGRITY_FAILURE","exit_code":None})
                    continue
                if check.isolated:
                    stage_fixture(root,isolated_root,check)
                row = run_check(check,isolated_root if check.isolated else root)
                row["isolated_fixture_output"] = check.isolated
                report["checks"].append(row)
                if check.integrity and row["status"] != "PASS":
                    integrity_pass = False
            report["input_sha256_after"] = inventory(root,chosen,native)
            report["input_hashes_stable"] = report["input_sha256_before"] == report["input_sha256_after"]
            successful = report["input_hashes_stable"] and all(c["status"]=="PASS" for c in report["checks"])
            if successful:
                evidence = GENERATED_EVIDENCE + (NATIVE_EVIDENCE if native else ())
                report["generated_evidence_sha256"] = {name:digest(regular_local(isolated_root,name)) for name in evidence}
                report["generated_evidence_json"] = {name:json.loads(regular_local(isolated_root,name).read_text()) for name in evidence if name.endswith(".json")}
                report["generated_binary_evidence"] = {name:{"bytes":regular_local(isolated_root,name).stat().st_size,
                    "sha256":report["generated_evidence_sha256"][name]} for name in evidence if not name.endswith(".json")}
            report["all_pass"] = successful
    except (OSError, ValueError, KeyError, TypeError) as exc:
        report["error"] = f"{type(exc).__name__}: {exc}"
    report["elapsed_seconds"] = round(time.monotonic()-start,6)
    report["optional_skipped"] = [] if native else ["native-segment-reuse"]
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--native",action="store_true",help="also run pre-existing native segment exact-copy proof (no re-render)")
    args=p.parse_args()
    report=execute(args.native)
    print(json.dumps(report,indent=2,sort_keys=True))
    return 0 if report["all_pass"] else 1


if __name__=="__main__":
    raise SystemExit(main())

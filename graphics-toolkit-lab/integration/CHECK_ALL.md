# Single local graphics-toolkit check command

From this folder:
```bash
python check_all.py > check-all-v6-result.json
python check_all.py --native > check-all-v6-native-result.json
```
The default uses fixed reviewed local test commands (includes the tiny synthetic FFmpeg encoding fixture). Optional `--native` also checks the two existing native clips and stream-copy assembly; no new native/browser model render. Third-party quarantined source is only hashed/verified, never installed or imported by this runner. No external network calls, installation, production queue registration or publishing.

## Non-mutating evidence isolation

The six fixture-producing groups (cache/raw-pipe, mesh preflight, scene plan, work budget, receipt-planning, optional native segment) execute in a private temporary tree containing only their explicit copied source closure, fixed scene contract/measurement inputs, and native input clips if requested. Copies are checked by SHA before execution. Existing benchmark files and final media outputs are **not copied into that tree**, so a fresh output must be created to pass. Existing benchmark JSONs, native evidence MP4, path/camera evidence, and the ten frozen historical check reports are hashed before and after. New JSON benchmark content and all evidence SHA-256s are embedded in the runner report; binary evidence is represented by size and digest (not duplicated into the checkout), then the temporary tree is cleaned up. No tracked evidence file is overwritten.

The pre-isolation test versions had written four earlier benchmark outputs. Their bytes matched the earlier native run report's recorded hashes exactly. We preserved those bytes under `prior-run-evidence/` with restoration receipt and restored the four original versions using **verified exact Git HEAD blob bytes, not checkout/reset**. The final non-mutating runs left git diff empty, with only new untracked deliverables/independent agent files.

## Checks and safety

Vendor source identity + negative tests; upstream source identity + negative tests; quarantine-next (Manifold/glTF), Lottie and Filament quarantined source identity + negative tests; core timing; liquid state; cubic path math; path-visual integration; original camera math and independent Three.js projection reviewer; glass material and refined containment standalone unit tests; original material surface/corrected UV and refined framing standalone tests; pinned camera comparison PNG pair and material A/B, B/C negative and D compact evidence digest-only checks; tiny cache/raw-pipe fixture; mesh descriptor; scene planner; work-budget optimizer; receipt-planning adapter; runner failure-path tests; optional exact native segment reuse. The camera, path-visual, material and glass tests use only existing verified Three.js and local source; no browser/WebGL render or network. Separate material, camera and glass visual/still experiments are deliberately excluded. Pinned evidence pair identity checks run in-process against fixed path/SHA lists; no renderer scripts or manifest-provided paths are executed.

Checks use absolute resolved paths to fixed trusted commands, no shell, a 180-second timeout per check, low-priority CPU, sanitized process environment (no inherited tokens, NODE_OPTIONS, PYTHONPATH, proxy or user-site loading). Identity failure prevents subsequent execution tests. Fixed source/test/measurement files and protected evidence are hashed before and after; fresh generated outputs are hashed only inside the isolated temp tree. All required checks and hash stability must pass for exit code 0. Optional skipped native check is explicit. Missing, linked, failed or timed-out checks fail closed. The trusted local PATH/tool binaries, toolkit source provenance and platform sandbox remain prerequisites. Identity verification does not establish execution safety, and quarantined code is never executed.

## Actual observed results

- Frozen v5 default/native runs: 29/29 at 23.043s and 30/30 at 26.982s, respectively; exact receipts protected in v6 and unchanged.
- Latest v6 default: **29/29 PASS**, 25.506s; native **30/30 PASS**, 31.109s; all fixed inputs and protected hashes stable, exact native segment digest unchanged. `check-all-v6-result.json`, `check-all-v6-native-result.json`.
- V6 focuses on corrective cold-cache probe security: MP4/MOV forced, file-only protocol, data refs/absolute aliases disabled, reject nonregular/linked paths and disguised local ffconcat text. Focused isolated report `check-all-v6-focused.json` records **7/7 shot-cache and 9/9 receipt-adapter tests PASS**, before/after prior-evidence hashes unchanged.
- Previous v4 default/native 25/25 at 25.662s and 26/26 at 31.780s; both receipts are protected in v5, unchanged.
- Previous v3 default/native runs 21/21 at 9.244s and 22/22 at 14.690s; both original V3 receipts are included in v4's protected digest inventory and remain frozen.
- Previous isolated v2 default/native runs: 15/15 at 9.296s and 16/16 at 15.151s, respectively. Their original `check-all-isolated-result.json` and `check-all-isolated-native-result.json` remained frozen and were included in v3's protected digest inventory.
- Native output digest still `ef1b870dafc356b2564aac6dbd536c0e31e951741ba8aa4f0ccfa2fecd8b2428`, 2,439,047 bytes. The native file in the checkout did not change.
- Runner tests **5/5**: missing check never invoked, simulated nonzero subprocess fails, symlink source refused, temporary fixture modifies only its fresh evidence and leaves original bytes untouched, fixed digest mismatch refused with no subprocess.
- Cubic path test group includes 9 original tests; path-visual 4, camera math 9 plus separate projection reviewer, glass 3+3, material 4+3 plus refined framing 3, work-budget 9, receipt adapter 9. All executed as standalone local tests; no native rendering from these additions. Lottie identity verifier hashes 12 source files/31,390 bytes; Filament verifier hashes 9 files/86,915 bytes (5 rejection tests), pinned manifests and exact source bytes only; no upstream code or shader execution.
- Earlier `check-all-result.json` and `check-all-native-result.json` retained unchanged as historical pre-isolation reports, **not** current evidence of the non-mutating behavior.

This is lab source/unit/evidence verification, **not** full reel QA or production/release approval. Output report always marks `production_ready: false`.

# Single local graphics-toolkit check command

From this folder:
```bash
python check_all.py > check-all-v3-result.json
python check_all.py --native > check-all-v3-native-result.json
```
The default uses fixed reviewed local test commands (includes the tiny synthetic FFmpeg encoding fixture). Optional `--native` also checks the two existing native clips and stream-copy assembly; no new native/browser model render. Third-party quarantined source is only hashed/verified, never installed or imported by this runner. No external network calls, installation, production queue registration or publishing.

## Non-mutating evidence isolation

The five fixture-producing groups (cache/raw-pipe, mesh preflight, scene plan, work budget, optional native segment) execute in a private temporary tree containing only their explicit copied source closure, fixed scene contract/measurement inputs, and native input clips if requested. Copies are checked by SHA before execution. Existing benchmark files and final media outputs are **not copied into that tree**, so a fresh output must be created to pass. Existing benchmark JSONs, native evidence MP4, path/camera evidence, and the four frozen historical check reports are hashed before and after. New JSON benchmark content and all evidence SHA-256s are embedded in the runner report; binary evidence is represented by size and digest (not duplicated into the checkout), then the temporary tree is cleaned up. No tracked evidence file is overwritten.

The pre-isolation test versions had written four earlier benchmark outputs. Their bytes matched the earlier native run report's recorded hashes exactly. We preserved those bytes under `prior-run-evidence/` with restoration receipt and restored the four original versions using **verified exact Git HEAD blob bytes, not checkout/reset**. The final non-mutating runs left git diff empty, with only new untracked deliverables/independent agent files.

## Checks and safety

Vendor source identity + negative tests; upstream source identity + negative tests; quarantine-next (Manifold/glTF) and Lottie quarantined source identity + negative tests; core timing; liquid state; cubic path math; path-visual integration; original camera math and independent Three.js projection reviewer; glass material and refined containment standalone unit tests; tiny cache/raw-pipe fixture; mesh descriptor; scene planner; work-budget optimizer; runner failure-path tests; optional exact native segment reuse. The camera, path-visual and glass tests use only existing verified Three.js and local source; no browser/WebGL render or network. Separate glass visual/still experiments are deliberately excluded.

Checks use absolute resolved paths to fixed trusted commands, no shell, a 180-second timeout per check, low-priority CPU, sanitized process environment (no inherited tokens, NODE_OPTIONS, PYTHONPATH, proxy or user-site loading). Identity failure prevents subsequent execution tests. Fixed source/test/measurement files and protected evidence are hashed before and after; fresh generated outputs are hashed only inside the isolated temp tree. All required checks and hash stability must pass for exit code 0. Optional skipped native check is explicit. Missing, linked, failed or timed-out checks fail closed. The trusted local PATH/tool binaries, toolkit source provenance and platform sandbox remain prerequisites. Identity verification does not establish execution safety, and quarantined code is never executed.

## Actual observed results

- Latest v3 default run: **21/21 check groups PASS**, 9.244 seconds; input/protected evidence hashes stable. `check-all-v3-result.json`.
- Latest v3 `--native` run: **22/22 check groups PASS**, 14.690 seconds; same input/protected evidence hashes before/after, fresh isolated JSON reports and exact native MP4 hash recorded. `check-all-v3-native-result.json`.
- Previous isolated v2 default/native runs: 15/15 at 9.296s and 16/16 at 15.151s, respectively. Their original `check-all-isolated-result.json` and `check-all-isolated-native-result.json` remained frozen and were included in v3's protected digest inventory.
- Native output digest still `ef1b870dafc356b2564aac6dbd536c0e31e951741ba8aa4f0ccfa2fecd8b2428`, 2,439,047 bytes. The native file in the checkout did not change.
- Runner tests **4/4**: missing check never invoked, simulated nonzero subprocess fails, symlink source refused, temporary fixture modifies only its fresh evidence and leaves original bytes untouched.
- Cubic path test group includes 9 original tests; path-visual 4, camera math 9 plus separate projection reviewer, glass 3+3, work-budget 9. All executed as standalone local tests; no native rendering from these additions. Lottie identity verifier hashes 12 source files/31,390 bytes with pinned manifest; no upstream code execution.
- Earlier `check-all-result.json` and `check-all-native-result.json` retained unchanged as historical pre-isolation reports, **not** current evidence of the non-mutating behavior.

This is lab source/unit/evidence verification, **not** full reel QA or production/release approval. Output report always marks `production_ready: false`.

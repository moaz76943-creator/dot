# Exact public release preflight — local only

**Status:** permanent read-only identity/closure gate + trusted clean auditor. No GitHub/network operations, package installation, arbitrary manifest execution or publication. Historical independent release receipts are untouched.

## What this closes

A previous clean V7 extraction missed the ignored `core/composition-lab/test-evidence.log` even though the working-tree test passed. The checker requires **an explicit complete public manifest of the committed tree**, excluding only root `CHECKPOINT.json`. It derives file path, Git blob/mode/size and SHA-256 from exact read-only local Git objects (no checkpoint bytes read; rejects partial/promisor repositories and nonregular modes). Public snapshot digest binds the commit, full sorted entries and exclusion. No untracked or ignored files can be implicitly used to satisfy test closure.

It parses trusted runner declarations and isolated staging lists with Python AST as data (never imports/executes that runner during extraction analysis). Every fixed, protected, check-source and static isolated fixture path must exist in the manifest. A missing ignored log is rejected even if the committed manifest and its exact extraction agree. Unsupported dynamic staging declaration fails closed. The AST gate covers the current fixed runner pattern, not arbitrary Python semantics.

Exact export verification rejects extras, omissions, checkpoint, symlinks/nonregular files or dirs, wrong executable mode/size/Git blob/SHA-256. Exported regular file modes must be exact 0644/0755. Root/directories opened without symlink following during file checks. Clean export runs must preserve every file and introduce no extras.

## Independently bound clean receipts

`verify_committed_release` recomputes the manifest from exact local commit, verifies clean export and runner input closure, checks independently trusted auditor proof SHA pin, exact public snapshot/commit and before/after identities, no extras and unchanged tree, raw default/native report SHA bindings. Each raw report must report all PASS with exact expected check names/order and native flag, stable input hash sets exactly matching manifest SHA values, no quarantine execution or production readiness. Reject stale receipt, wrong proof, failed/missing group or wrong report SHA/input. `publishable_snapshot_checks:true` means only that these snapshot checks are verified; `publication_authorized:false` always. A verified receipt is not an actual user authorization, security sandbox certificate, creative QA, performance guarantee or license review.

Trusted callers must not use `verify_release(manifest,committed,...)` with a self-generated fake committed object or derive trusted auditor pin from untrusted JSON. The production-facing wrapper derives committed data from Git independently. Trial fixtures construct synthetic receipts solely to exercise rejection, not certify an actual release.

## No manual receipt format bottleneck

`audit_clean.py` accepts exact commit and two independently established trust pins: public snapshot SHA and fixed runner SHA. It refuses mismatches before executing anything. From reviewed local Git blobs it creates an isolated fresh temp public tree, verifies exact identity, invokes ONLY fixed `python -B integration/check_all.py` and the same with `--native` (existing tiny fixtures/stream-copy checks, no extra native visual render), checks actual subprocess exit0, parses/verifies raw reports, verifies every exported file after each run. Then it writes raw default/native report bytes, explicit full public manifest, strict proof envelope, and audit summary to a new local output directory outside the export. The envelope hashes the actual outputs and exact before/after snapshot. The auditor itself is the trust boundary; callers must independently trust source review and receipt pin. It clears ambient tokens, proxy, NODE_OPTIONS and PYTHONPATH but is not a replacement for OS sandbox/network policies. No caller-supplied arbitrary command, shell script, remote URI, checkout or push.

Example (reviewed corrected commit; output path must be fresh):
```bash
python -B audit_clean.py --repo ../.. \
  --commit 95824fd5bacec94a0acb8d80690a5b7dafed1d37 \
  --trusted-snapshot-sha256 3c428cfc326bf149f19e17142bb83c894d19978656041ca60c5a507b5b665758 \
  --trusted-runner-sha256 0b8b3c80634de0b62b0915013a19178ed464de3aeb02c016f275b4293967b75e \
  --output-dir /tmp/dot-public-clean-audit-new
```

## Tests and measured identity

`python -B -m unittest -v test_release_preflight.py` — 9/9 PASS (0.038s locally). Fixtures test exact synthetic receipt, missing ignored protected log in otherwise exact export, missing/mismatched closure, checkpoint/omission/symlink/mode/content rejection, stale/untrusted proof, missing check and wrong input SHA, mutated/extra export receipt, wrong snapshot/runner pin and fixed invocation nonzero exit.

Actual local read-only commit 95824fd: 420 public blobs, 16,931,495 bytes, 118 required paths, no missing closure; manifest + closure verified in 0.257s. The corrected composition log is explicitly tracked (832 bytes, Git blob 7211c6a94d7c6fc3e087e4f71b748814f1fdf51e). `actual-snapshot-summary.json` records identity only, not a clean release certificate. Full candidate manifest was written to /tmp to avoid duplicating a large public-tree inventory in the toolkit. Historical independent proofs remain intact.

Original standard-library implementation under toolkit performance MIT license.

### Actual clean auditor execution, corrected commit

The trusted auditor above ran against commit 95824fd in a fresh exact 420-file public export: default **33/33 PASS**, native **34/34 PASS**, full tree identity unchanged after each run, 56.542s total. Strict envelope SHA-256 `8becdd5ced89699d6926cf26a8cc3f1874f0ff67be1e76a3a6d3ff162f927e18`; summary and envelope preserved here. The raw default/native reports and explicit manifest are retained at the fresh local output directory `/tmp/dot-public-clean-audit-95824fd` for independent digest verification; this is not a remote/publication action. The prior vendor proof is unchanged. Replay the pinned auditor to regenerate raw receipts if temporary storage is removed.

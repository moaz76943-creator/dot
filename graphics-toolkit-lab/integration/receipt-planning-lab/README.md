# Receipt-planning lab — original content proof / budget adapter

**Status:** local mechanical tests only, no real reel and no publication. This adapter connects the already tested `performance/shot_cache.py` and `integration/work-budget-lab/work_budget.py`. It does not alter those modules, the production renderer, or prior evidence. Caller code and independent proof journal must be trusted; no commands or imports are accepted from JSON.

## Why and exact identity

A content key includes actual SHA-256 values of every declared source/runtime dependency, renderer tool executable/version fingerprints, exact encoding dimensions/fps/frame count/codec/CRF/preset/stage, and explicit adapter qualifiers. Qualifiers are:
- primary renderer, seed, scene/dependency state digest, source-closure attestation digest, timing-attestation digest;
- `clock_mode=shot_local` only with explicit independent-local-clock attestation and frame origin zero; otherwise absolute mode with exact absolute start frame and independent=false.

A repeated animation at two timeline positions may share content only if a trusted caller independently proves local-clock independence (no global state, transitions, audio/captions, position-dependent simulation, unlisted assets). If absolute clock is required, start origins enter the key and do not collide. Immutable closure and attestation must be produced by actual independent review, not fabricated by a manifest. This adapter does not discover transitive dependencies or certify the attestation's provenance.

## Cache and proof

`ProofStore(cache_root,proof_root)` accepts two existing separate private trusted local directories. Per-key flock is acquired before inspecting/rendering. A cold object uses the original deterministic cache, then verifies local regular MP4 bytes and exact original mechanical receipt; separately forced MOV-only, file-protocol-only ffprobe verifies expected silent video and codec/frame metadata (external references disabled). Verify output and receipt hashes before/after probe; independently recorded proof includes content key, output SHA and byte count, exact receipt SHA and observed metadata. Proof is atomically created without replacing prior proof. On hit, compare the journal and actual output/receipt metadata and re-hash (including recheck source closure around use).

Missing proof, missing media/receipt, changed receipt bytes, output corruption or proof disagreement **HOLD** without auto-overwrite/re-render. This is conservative and requires deliberate repair/reaudit. Cache and proof roots must be trusted/immutable; malicious synchronized editing of both stores, source mutation then reversion, unlisted dependencies, or a dishonest trusted callback are outside this fixture's trust model. The proof journal must be independently protected (in production signed/append-only or separately authenticated ledger). A key match alone never authorizes publication. Existing stack sandbox, actual graph provenance and creative/mechanical QA remain required.

`resolve(recompute, trusted_render)` accepts trusted local functions only. The callback itself is not supplied by source manifests. It is called once on a cold cache under the per-key lock; concurrent identical requests then independently verify and reuse. No guarantee about unmanaged callers who write into this same cache directory or do not use this lock. This lab's single-flight is local to participating workers only.

## Budget adapter

`adapt_plan(plan,bindings,store)` validates original work-budget task graph and absolute intervals. A binding is a trusted function returning the full composite content key and inputs, one per qualified shot. Plan input key and actual derived key must match exactly. Spec.frame_count matches the absolute interval length, fps fixed 30. Bindings are rechecked after proof inspection. Caller-supplied cache receipts are refused; authoritative verified output digests come only from this proof store.

For identical cold keys, choose stable representative among dependency-independent compatible shots (prefer existing exact active task, then known costs/earlier frame as tie-breakers). Other requests wait for verified owner proof; they do not enter candidate launches or pretend to be completed. Only after verified immutable output exists can multiple timeline placements receive individual reuse receipts for that output. Different keys remain independent. All frame intervals and assembly indices are unchanged. Unqualified routes stay held independently. If a tampered/held object has an active worker, preserve its resource reservation but use an internal planning quarantine sentinel to prevent forecasting that output as a usable dependency. That sentinel is not a renderer selection. No active process is interrupted.

The resulting `optimizer` projection is not an execution instruction. An authoritative global resource ledger, per-job/content lock, correct immutable snapshot and actual completion receipts are still mandatory before running work.

## Measured fixture (latest)

Run `nice -n 15 python -m unittest -v test_receipt_adapter.py`: **9/9 PASS**, 14.193 s. All artifacts are temporary except benchmark/test receipt.
- Silent synthetic 64×96 six-frame H.264 fixture, actual encode count in concurrent test **one**, parallel request verified same proof, new ProofStore instance resumed and reused.
- Cold end-to-end verification 1.169 s; contending request 1.480 s (includes wait for lock); independent subsequent hit 0.569 s. The warm/cold comparison is ~2.05× on this tiny fixture only; not native/browser/full-reel throughput.
- Exact proof roundtrip; output 2,943 bytes SHA-256 `55a4048d2750ecf214e23d389bec6a18385ea1c1445436d524795906f3dd4413`.
- Tests cover source/runtime/encoding/seed/state/clock differences; incomplete or unqualified closure refusal; cold single-flight then verified reuse/restart; no repeated timeline indices, unqualified route isolates; tampered receipt and output, missing proof, false plan receipt; active tampered object preserved but not usable, dependent held. Actual benchmark in `benchmark.json`, tests in `test-results.txt`.

No original clips modified or repeated native render. Fixture creates only basic synthetic RGB, no imported art. Original Python source under toolkit performance MIT license.

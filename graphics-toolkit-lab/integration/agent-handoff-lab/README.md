# Agent handoff gate: deterministic single-direction work, not a chat loop

Original local MIT validation module. **Synthetic tests only.** No agent
creation, renderer, network, files, commands, credentials, spending or publishing.
It adds a small acceptance gate to the existing authoritative scheduling ledger
and immutable receipt cache; it does not replace either or create another one.

## Contract

`evaluate(plan, events, reservations, trusted_observations=None)` is pure
in-memory JSON validation. `loads(payload)` rejects duplicate keys, nonfinite
values and >1 MiB raw input. Identifiers are bounded ASCII tokens (no paths,
URLs, commands or executable source); artifacts are IDs, byte counts and exact
SHA-256, not filenames. Canonical sorted manifest/plan digests bind receipts.

1. **Manager plan.** Manager fixes job, unique topic, fixture, lane, immutable
   input SHA, attempt, scope and authoritative lease SHA. Worker and verifier
   are distinct from each other and manager. Manager reserves one job through
   the existing ledger under its actual lock. Different topic/fixture lanes
   can run independently; collision or changed attempt holds only that job.
2. **Implement.** Worker emits immutable manifest of actual artifact IDs,
   sizes and digests. No PASS claim from the worker accepted as independent QA.
   Manager routes same job to verifier; a prior incomplete attempt is resumed
   from original journal, not relaunched because a timer wakes.
3. **Verify independently.** Trusted verifier/manager reads actual artifacts
   and computes their SHA/size using the existing local proof store or
   approved media verifier. It supplies actual independent observation rows to
   the gate, NOT worker self-reported values. Required checks:

   | scope | required measured checks |
   | --- | --- |
   | synthetic | identity, fixture, contract |
   | reference | identity, mechanical, policy, contract |
   | candidate-review | identity, mechanical, visual, audio, policy |

   Every record includes job/input/attempt/lease/scope/plan SHA, verifier,
   output manifest SHA, unique check and measured PASS/FAIL/HOLD, plus exact SHA
   of the underlying measured receipt. Verification event lists exact
   canonical digests of all trusted records. Unknown/missing, unmeasured,
   stale, failed, duplicate or fabricated receipts hold the job. Actual
   artifact digest/size must match exactly; synthetic scope cannot qualify
   candidate review. Root verifies the measured receipt source and bytes
   outside this pure validator.
4. **Manager decision.** Root explicitly accepts *review* only after all
   independent requested receipts match, otherwise HOLD. Result is
   REVIEW_ACCEPTED, not publish, release approval or launch permission.
   Every response sets all three of those flags false.

The reservation and observation arguments are authority boundaries: the
caller must independently acquire the current locked ledger snapshot and
read real artifact/check receipts. Arbitrary user/worker-provided JSON is
not authority. This module validates their bindings; it cannot authenticate
an actor name, prove the truth of fabricated external observations, hold an
OS lock, or certify a video's quality from a hash. Do not let a worker
construct the trusted arguments itself. Use current assigned identity from
the existing coordinator, not an ID asserted by the worker. Validate and
commit state atomically under the existing external ledger lock. A stale
lease/attempt is not repaired by writing a new receipt or by relabeling scope.

## Actual studio integration plan (not wired automatically)

- Root creates 5–10 independent plans from the authoritative topic and
  work-budget ledger (avoid duplicate active or completed topics/fixtures).
- Each implementer receives only immutable scene recipe, exact source/runtime
  pins and assigned output IDs. It owns its isolated lab workspace, not the
  stable production branch. Actual primary render proof goes through
  receipt-planning-lab; existing workers retain their reservations on wake.
- An independent reviewer receives final actual output/verification receipts;
  validate mechanical/audio/captions/visual/policy checks in the existing
  studio's proper scope. A 2s native reference and its failed duration pulse
  gate are not a full reel PASS. Candidate scope requires actual full-duration
  evidence; no switching scopes to bypass a missing/failed gate.
- Manager can accept the exact independently verified result for review,
  or keep the failing job quarantined and correct it separately. Other valid
  jobs continue. Merge a tested lab change into stable only through the
  existing reviewed engine release process; do not allow workers to mutate
  running stable batches. Actual publishing remains official API workflow,
  owner direction and its original explicit quality/approval gates.

A single job emits a bounded plan and up to three binding events, rather than
agents debating or exchanging large raw assets. No scores are invented; all
measurements are external, and HOLD is localized. The existing global
scheduler—not this module—enforces max CPU/browser capacity and actual leases.

## Verification

`python -B -m unittest -v test_handoff` — 13/13 synthetic tests: sequence,
nonpublishing, duplicate topic isolation, reserved/in-flight resume,
stale attempt/lease, wrong actor, changed actual bytes, fake/missing receipts,
failed/unmeasured QA, invalid path/publication decision, duplicate JSON,
scope mismatch and completed reservation lacking history. No production
integration or speed/quality gain is claimed. Original source is under the
toolkit performance MIT license.

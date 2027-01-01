# Manager replay — real existing evidence, intentionally HOLD

This original MIT integration pilot uses the canonical artifact manifest/digest
from agent-handoff-lab. It performs actual read-only observation of an immutable
publicly identified golden reference from the existing authorized local
dot-recovery tree, not another rendered video or synthetic receipt.

- Source commit: 5e78f51a8851f723c7ca23572a35cebc38cbac23, exact source manifest.
  The 2,243,522-byte native oven golden (60 frames, 1080×1920, 30fps) is read
  at one fixed source-relative path, recomputing SHA-256 and Git blob SHA.
  Both match exact committed identities. No media copied into this lab.
- Hardened reference measured receipt produced earlier records the same exact
  output bytes, one actual render and equal native packets/decoded frames.
  That run's temporary media was deleted; this replay reads the **existing
  golden only** and binds the earlier packet/decode result as a historical
  receipt, not freshly executed codec measurement. It does not infer identity
  of missing newly rendered media.
- Existing V10 independent clean proof for f5b43d2 (53/54 check groups,
  505 exact source files unchanged) is actual **source snapshot verification**,
  not independent creative/media QA. Neither historical file authenticates
  producer/verifier identities or a live authoritative lease. The current
  manager may not invent worker IDs, infer authority from file author, create
  synthetic PASS events or use its own observations as another verifier.
  The handoff state machine is not fed a fabricated event journal.
- C011 actual diagnostic remains HOLD_PRETEXT_REQUIRED: encoded titling
  prevents exact pre-text background contrast measurement. Only the existing
  pinned diagnostic JSON is read; current replay does not access private
  media, remeasure pixels or claim that preview's bytes are present.

Run from this directory in the existing local workspace:
`python -B replay.py`, then `python -B -m unittest -v test_replay`.
The authoritative dot-recovery subtree must be adjacent to the local lab;
if absent, HOLD rather than download or accept alternative paths. Five
fixed evidence file bytes are independently pinned; neither a receipt nor
the caller can choose a filepath, model or command. No network, process
execution, render, asset creation, publish, spending or approval flag.

Actual results in replay-evidence.json and seven passed tests:
1. Existing reference byte identity PASS, handoff HOLD for missing authenticated
   roles and lease/real measured event journal.
2. Actual candidate-review request HOLD because the known 2-second reference
   is not complete caption/audio/visual/policy QA.
3. Actual historical old-adapter content key differs from hardened content key
   despite identical output bytes: stale-input HOLD, no cache reuse approved.

This complements the existing scheduler/receipt store without extra agent
conversation or production bottleneck. Root authenticates real assignments
and lease through its authoritative ledger, measures actual output via the
independent verifier, and only then calls the state machine with trusted
observations. If any fact is absent, preserve HOLD; this does not dispatch,
approve release or publish.

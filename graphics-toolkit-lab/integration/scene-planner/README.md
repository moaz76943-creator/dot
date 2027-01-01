# Scene-plan and budget router — local lab, not production

**Status:** source-only original Python validation. No rendering, no network, no external source code, no schedule or publication. The module loads only the toolkit's fixed `integration/scene-contract.json` and measured gear-fixture JSON from the core lab. User-controlled JSON references opaque IDs, never file paths, URLs, executable snippets, shell arguments or imported modules. Camera identifiers are enums. Descriptive strings are human-readable labels, not source code; a renderer must never execute them.

## Purpose

Fail planning errors before any expensive browser render: 30fps frame clock, absolute contiguous half-open intervals `[start_frame,end_frame)`, first starts at 0, last ends at total, 1–1800 frames (up to 60 seconds), distinct shot IDs, closed declared dependency IDs, exact SHA-256 match with a **separate trusted registry**, relevant source provenance and permitted rights. Each shot must state visible action and distinct visible result. For app UI scenes, at least one referenced source must be marked verified current owner app UI. Output is fixed 1080×1920/H.264/CRF18/yuv420p, independent of budget recommendation. JSON bounded 1 MiB, up to 80 shots/256 dependencies. No paths accepted in IDs.

## Schema

Scene plan root:

- `contract_version`, `fps`, `output`, `total_frames`: match fixed contract.
- `dependencies`: list of unique `{"id":"gear-mesh","sha256":"<64 hex lowercase>"}` entries; every one must be referenced by a shot or runtime IDs. The registry must separately know and verify every ID/hash, source record hash, license and commercial-rights flags.
- `runtime_ids`: nonempty list of declared runtime closure identifiers.
- `shots`: required fields in scene-contract plus `purpose`: `layout_check`, `native_review` or `detail_check`. Profiles use the scene-contract enums. Camera tracks use locked/dolly/orbit/pan/macro_push/tracked (planner labels only; no camera execution). Renderer route primary or alternate ID. Only primary is currently eligible as an existing *development* route.

Trusted registry is a separate list of entries with exact fields:
`id,sha256,kind,origin,license,source_record_sha256,verified,commercial_allowed`.
Kinds: asset/runtime. Origins: owner_original, owner_app_current, open_source, cc0. Conservative license allowlist; unknown rights/licenses cause rejection. The caller, not the plan, must independently verify actual bytes, closed runtime/source graph and provenance receipts. The planner binds declared provenance in an additional canonical `provenance_registry_sha256` so changing source evidence changes the receipt even if the plan SHA is unchanged. It does not read files supplied by callers and cannot prove caller registry truth by itself.

## Routing decision

| purpose/profile | budget | interpretation |
|---|---|---|
| layout_check | preview | 540×960 layout test only; never a native output |
| native_review on macro_3d or ordinary profile | balanced | native resolution and CRF18; review actual motion and visual story |
| mechanism_reveal, or explicit detail_check | detail | retain important detail at native resolution, evaluate if the added cost is justified |

Measured native gear scene B took 43.6 seconds for 60 frames; C took 47.1 seconds, an observed ~8% increase with intentionally changed geometry and visual quality. The router includes those observations for relevant macro/mechanism profiles only, explicitly as gear-fixture references. Preview time is unknown; all requested-shot and whole-reel predictions are null, because scene complexity and host load differ. No automatic reduction of output resolution, encode quality, frame count, materials or motion fidelity is performed. Budget marks a review workflow, not an assumption that all scenes run at those measured speeds.

Primary maps only to the existing Three.js/Givemotion/FFmpeg route marked development in the contract. HyperFrames and other route IDs are placed in quarantine (`HOLD_ROUTE_UNQUALIFIED`); they are not executed and do not block planning of otherwise eligible shots, but the plan's full assembly remains not ready. No silent fallback. A malformed timeline or integrity contract refuses the plan entirely.

## Actual tests

`nice -n 15 python -m unittest -v test_scene_planner.py`: 9/9 PASS (0.018s observed).
- Contiguous frames, three budgets, measured reference binding without runtime extrapolation.
- Alternative and unknown route quarantine; primary remains eligible.
- Timeline gap/overlap/tail mismatch, repeated shot ID, duplicate asset.
- Dependency hash mismatch/missing runtime, revoked rights, rejected license, provenance receipt change.
- App UI provenance rule.
- Oversize/malformed JSON, nonfinite values, paths disguised as route IDs, non-string camera/action payload.
- Wrong fps/quality/total frames rejected.
- Synthetic 30-shot/1800-frame plan parsed and checked in **0.000829 second**. This measures pure metadata preflight only; no real asset hashing or graphics rendering. Actual receipts are `test-results.txt`, `benchmark.json`.

## Safe adoption

Use before asset build, render queue and cache key generation. Provide an independently validated provenance registry and exact dependency closure. Verify actual source bytes in immutable snapshots using the separate content-addressed cache layer. Process eligible shots independently only after current actual QA, sandbox/runtime and source restrictions pass. Quarantined shots cannot be assembled as a finished reel. A `READY_LAB_PLAN_ONLY` is not a creative or mechanical approval; `complete_render_ready` is always false. Labels do not prove factual accuracy, hook quality, real semantic motion, safe imagery, physical behavior or actual path/texture/3D provenance. Native preview→full, exact segment checks, audio and caption QA remain mandatory.

Original code under the toolkit performance MIT license; no external libraries installed or executed.

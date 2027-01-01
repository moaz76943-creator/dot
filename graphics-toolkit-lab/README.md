# Dot Graphics Toolkit — lab 0.1
**Development repository.** Not a replacement for the already proven production renderer until controlled tests establish the result. Arabic owner brief: [OWNER-GOAL-AR.md](OWNER-GOAL-AR.md). Source/decision audit: [research/TOOL-AUDIT.md](research/TOOL-AUDIT.md).

## What is implemented
- Verified original source snapshot (not a speculative install): [vendor](vendor/README.md). One shared Three.js 0.184.0 source, reusable Givemotion 0.1.9 source subset, original MIT/OFL notices. Do not confuse the reduced subset with the full original Givemotion protected 136-file runtime.
- [Core](core/README.md): reusable original rounded geometry, material presets, lights, procedural reflection environment, camera tracks, deterministic easing and instancing. gear-reveal-core-demo.html is the root entry point; a native CPU preview was reproduced byte-for-byte after switching to the single shared vendor.
- [Performance](performance/README.md): content-closure cache, single-flight lock and atomic receipts, exact FFprobe verification, direct raw frame assembler. Both source and output are checked before reuse; artistic QA and owner rules are never bypassed.
- [Upstream reference audit](upstream-audit/README.md): precise public Git commits and original licenses for Sculta CAD, HyperFrames and Anime.js. 11 exact references plus 47 source/license files (44 source files, 336,623 bytes) from the three official pinned commits; [code inventory](upstream-audit/code/CODE-MANIFEST.json). Anime.js static-import closure, HyperFrames contracts, Sculta analytic geometry. Not installed runtimes; real execution still HOLD.
- [Scene contract](integration/scene-contract.json) separates geometric assets, cameras, action, visible result, timeline and release checks. [Capabilities](integration/CAPABILITIES.json) identifies proved modules and untested optional adapters.

## Measured development evidence
| Evidence | Result | Limitation |
|---|---|---|
| Source inventory | 90 files; 4,239,252 original bytes | Verified local subset only |
| Source integrity negative cases | 7/7 | Missing/changed/extra/duplicate/symlink/traversal |
| Core tests | 5/5 | Unit and geometry checks |
| Upstream integrity negative cases | 3/3 | Exact Git blob + SHA-256, mutation/missing rejection |
| Real 2.0s core preview | 540×960, 15fps, 30 frames; repeat SHA exact, SSIM 1.000 | Not a full native reel |
| Preview iteration | 25.3s rejected framing/full-res canvas → 7.5s/7.0s | Observed, not controlled A/B; shared-vendor repeat under concurrent load 14.4s, same output |
| Performance fixtures | 6/6 | Synthetic fixture, not Chromium |
| RGB raw vs PNG intermediate | 0.184s vs 0.406s; 2.20×; encoded and decoded output identical | 108×192, 30 frames, one thread; do not extrapolate |
| Content cache | 0.348s hit vs 1.644s miss; 4.72× fixture | Cache validates mechanical bytes, not creative approval |

## Repeat local checks
    python3 integration/check_toolkit.py

Optional real rendering: use the existing vetted full renderer from the toolkit root; see core/README.md. No automatic installation.

Next: a controlled A/B at 1080×1920, 30fps, 60 frames on three scenes (metal mechanism, realistic product/material, and app real-UI action). Compare the same source, camera contract, audio/encoder settings, exact frames and visual quality, measured cold/warm wall time and memory. Test actual isolated upstream adapters only after a pinned source/dependency audit. Full-reel ≤90s remains a target, not a result. Do not automatically publish or change existing applications.

Root repeats confirmed exact byte equality. Observed raw/PNG ratio 1.87–2.20×; cache miss/hit 1.82–4.72×, under varying load. See [all fixture runs](integration/REPEAT-MEASUREMENTS.json). These are not full-browser speed claims.

## Isolated source and promotion policy
Copied source is separated from active code. `upstream-audit/code/` is quarantine: its licenses and identities are recorded, but it must not be auto-loaded, installed, or used by the production entry point. `upstream-audit/runtime-proof/` contains a deliberately limited, explicitly invoked Anime.js timing experiment (15,046 seeks, no replay-order drift). A timing-only pass is not visual or production approval. See its README for the separate source integrity, execution review, functional and promotion gates. Sculta and HyperFrames remain source-only candidates. Only independently reviewed, tested adapters can graduate into the core. Do not weaken any safety enforcement or execute unreviewed commands from upstream documents.

## Native materials experiment
[Realism lab](core/realism-lab/README.md): actual 60-frame A/B at 1080×1920 and 30fps. Baseline 39.2s, enhanced 43.6s renderer time. More convincing reflections and material separation, but chunky gear geometry still stylized; **HOLD for production quality**. No change to stable core. The test videos are development evidence only, not reels for publication.

[Precision geometry C](core/realism-lab-v2/README.md): grounded base, revised tooth profile and subdued material texture; 47.1s for the same native 60-frame audition. More convincing but still stylized, production HOLD. [Native segment reuse](performance/segment-reuse/README.md) combines compatible silent segments losslessly in 0.13–0.265s; verifies exact compressed packets and decoded pixels. Full verification took 4.3–12.9s. No complete-reel speed claim.

[Liquid effect lab](core/effects-lab/README.md): parametric rising surface and deterministic particles, three geometry budgets; four tests and three actual sampled stills. Original low-cost stylized prototype, not physically verified or production ready. [Next source quarantine](upstream-audit/quarantine-next/README.md): 22 source/license files (250,170 bytes) from Manifold and glTF-Transform; exact pins and hashes, no runtime execution or registration. Purpose: offline topology validation and asset optimization, not additional per-frame overhead.

[Mesh preflight](performance/mesh-preflight/README.md): original bounded standard-library asset validation for indices, duplicates, degenerate geometry, edge multiplicity, connected components, consistent closed-mesh volume, bounds and attribute preservation. Nine synthetic tests passed; not a replacement for full solid topology or a claim of external-library integration.

[Absolute 2D vector path lab](core/path-lab/README.md): original bounded cubic geometry, robust extrema, immutable arc-length lookup and deterministic distance seeking. 9 numerical tests, no quarantined imports. [Source-only Lottie vector path audit](upstream-audit/quarantine-effects/README.md) preserves 12 pinned MIT files and identifies limitations; no player/runtime execution. [Scene-plan preflight](integration/scene-planner/README.md) checks bounded absolute frame plans, exact dependency and provenance receipts and rejects unqualified alternative routes before renders; 9 tests. [Controlled liquid presets](core/effects-lab/PRESET-BENCH.md) measured 9 stills at 540×960: balanced is preferred on this simplified prototype, warm samples 180.7/189.9/206.7ms, no complete video estimate.

## Unified lab check (no production release)
From toolkit root, `python3 integration/check_all.py` runs the isolated default 15 check groups. Optional `--native` adds exact segment reuse of existing benchmark clips, for 16 groups. Installed Node 24, Python 3, FFmpeg/ffprobe and platform sandbox required; no auto-install or network. Frozen prior evidence is checked and unchanged. See [CHECK_ALL.md](integration/CHECK_ALL.md) and [isolated native result](integration/check-all-isolated-native-result.json). No third-party quarantined source is executed.

[Vector path visual integration](core/path-visual-lab/README.md): an original stylized 3D carrier and SVG stroke driven by the same immutable 2D path, target visually activates on arrival. Four integration tests and three actual stills, no full video; no production or physical simulation claim.

## Expanded visual and CPU planning labs
[Camera and safe framing](core/camera-lab/README.md): bounded absolute-time poses, moving target, projection and near/far constraints, explicit fallback or rejection; 12 tests including off-axis matrix comparison to Three. Numerical model-only proof, renderer adapter and continuous animated geometry still require review. [Work budget](integration/work-budget-lab/README.md): 9 tests of deterministic resource- and dependency-aware scheduling, cache digest validation and resume semantics; 12s to 6s projected synthetic schedule, not measured renderer throughput. [Glass realism lab](core/glass-realism-lab/README.md) and [refinement](core/glass-realism-lab/REFINED.md): real stills improve curved reflection and remove outside liquid band; still milky/acrylic and expensive, production HOLD. [Independent release proof](integration/release-clean-proof/da3a596-proof.json) confirms exact prior 306-file tree clean extraction and 16 groups+4 tests. Updated unified runner V3: 21 groups default / 22 native, past evidence remains immutable. See [native evidence](integration/check-all-v3-native-result.json).

## Material surface, framing and content-closure receipts
[Material surface lab](core/material-surface-lab/README.md): original deterministic seeded microtexture; [corrections](core/material-surface-lab/CORRECTED-REFINED.md) remove radial UV moiré and use shared camera planner to avoid clipping. D has one real still, 61 sampled projections within bounds, visual quality still simplified and warm time unmeasured; production HOLD. [Camera visual adapter evidence](core/camera-visual-lab/README.md): six actual 540×960 color-ID geometry masks demonstrate planned margin >=14.8px versus fixed crop violation 43.2px, not cinematic output. [Receipt-planning adapter](integration/receipt-planning-lab/README.md): strict exact closure+runtime+settings, immutable proof store, tamper hold, concurrent fixture only one encode per identical request; nine tests, cold 1.169s/contested 1.480s/subsequent verified hit 0.569s, synthetic tiny fixture only. [Filament shader reference quarantine](upstream-audit/quarantine-pbr/README.md): nine exact source/license files, 86,915 bytes, pinned Apache-2.0; no shader invocation, new renderer, install or production integration. Five inventory negative tests.

## V6 verification and strict local MP4 cache
The cold cache probe now forces the local regular MP4/MOV input contract with file-only access and disabled external data references. A disguised local ffconcat was rejected both directly and on the cache miss, with no receipt or video committed; 7 cache and 9 receipt tests passed. V6 29/29 default, 30/30 native in 31.109s with all previous evidence unchanged. See `integration/check-all-v6-native-result.json` and `integration/CHECK_ALL.md`; no actual new reels or production qualification.

## V7 composition, stage structure and PBR lighting
[Composition planner](core/composition-lab/README.md) bounded safe-zone/occupancy selection stable across sampled poses (8 numerical tests; box union, not visible silhouette). [Storyboard gate](integration/storyboard-lab/README.md) bounded JSON, roles, visual problem/action/result, hook, camera variety, no duplicate declared scenes or active CTA before payoff (10 tests). Requires scene-planner provenance and human visual/factual review. [PBR studio](core/pbr-studio-lab/README.md) original conductor/dielectric presets and improved light rig, actual D/E stills, 3 tests; steel contrast improved but still stylized and cold single sample 2034.455→2463.870ms, production HOLD. Unified V7: 33/33 default, 34/34 native, all prior evidence unchanged. Independent [clean sixth proof](integration/release-clean-proof/a9f38b5-proof.json) 396 files unchanged, 30/30 V6 native.

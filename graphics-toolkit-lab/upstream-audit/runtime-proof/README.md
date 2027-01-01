# Anime.js v5 pinned source — isolated runtime proof

**PASS (limited to JS timing; not video)**. Source commit 271ec6787976305647d63cb4d406a8b3ca4fe447. The test re-hashes all 33 preserved JS source files and the LICENSE against the pinned source manifest before dynamic importing the timeline and engine modules. No npm registry, installation, package scripts, remote requests, publishing, audio, frames, or Chrome used.

Manual/static source inspection: the engine constructs its clock at import and registers a visibility-change handler only if browser globals exist. Node path references its ordinary timer methods; this proof explicitly pauses the engine, disables its default main loop, sets ms time unit, and creates timelines with autoplay=false. Source scan found no executable external static imports, node file/child process operations, network calls, eval or dynamic imports in the preserved runtime closure. JSDoc references and URLs in comments are not executed. The invocation uses Node permission mode with file reads limited to the lab directory; no fs write/child-process/worker permissions granted, and no claim that this alone is comprehensive process/network isolation.

Command from graphics-toolkit-lab:
```bash
node --permission --allow-fs-read="$(pwd)" upstream-audit/runtime-proof/anime-seek-proof.mjs
```

The result JSON is stdout of the actual test; stderr empty. Node v24.24.0. Test runs against the original Dot frameTime and linear evaluateTrack, using absolute seek at index/fps times on two independent plain-object properties. Three lengths 2, 8, 30 seconds; 24, 30, 60 fps each. Forward, reverse and seeded shuffled frame order, repeated identical seeks, before-motion and after-motion holds, exact start/middle/end samples. Also tests 3 loop iterations in normal and alternate mode, including exact iteration-boundary samples.

Measured: 15,046 seeks in total, maximum reference deviation across linear cases 2.778e-9 numeric value units, zero replay-order deviation, zero muted callback calls. Loop error <= 1.111e-16. Observed test runtime 138.6 ms in this execution, local machine only; not a speed benchmark for rendered frames, not proof for CSS, Three.js scene materials, native spring, caption visual/typography, or complete video. All test outputs are inspectable in anime-seek-proof.json. More complex scene and browser integration remains a separate qualification stage.

## Quarantine and promotion status

The existing upstream-audit/code directory is a **reference/quarantine** of source, not production dependencies. It must not be auto-loaded, registered as a plugin, or imported by the stable engine. This proof is intentionally outside production, with an explicit runtime invocation and pre-import integrity gate. No general trust or safety certification has been granted to the upstream packages.

| Stage | Anime.js subset | HyperFrames / Sculta subsets |
|---|---|---|
| Pinned source integrity | VERIFIED, SHA-256 against manifest and recorded Git blobs | VERIFIED previously, source only |
| Safety screening for the precise execution | LIMITED REVIEW completed for pinned Anime.js closure, manual static scan plus permission-limited Node test | NOT REVIEWED FOR EXECUTION — hold in quarantine, never load by default |
| Functional execution | PASS: plain-object timing only | NOT RUN |
| Production promotion | HOLD | HOLD |

Promotion requires: (1) independently reverify source identity and exact allowlisted files; (2) security review of all actual import closure including transitive packages, browser APIs and permissions, with explicit denials/holds respected; (3) test in isolated environment without secrets, network activity or package lifecycle scripts; (4) test visual integration and motion determinism on the same pinned input/resolution, include regressions for absent dependency and malformed input, measure resource and quality evidence; (5) artifact evidence and review approval before registering the new adapter. Re-check each new commit. A source-only or numerical PASS is never a substitute for this gate.

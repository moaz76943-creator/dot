# Claude Code Reels Studio | استوديو الريلز للابتوب
Compact independent source-only studio using verified Dot code. Dot remains primary (70%); this secondary track (30%) operates without Claude Code, simply with local CLI. No automated publication or paid provider.

## Start
1. Read docs/RUNTIME.md. Source and fonts included, not Chromium runtime, models, API keys, photos, audio or videos.
2. Open this directory in Claude Code if authorized, or use an ordinary terminal. CLAUDE.md is project guidance, not a necessary runtime.
3. Run: python studio.py doctor
4. With pinned verified local Chromium runtime: python studio.py --runtime-dir /verified/chromium-cache demo --job first-demo
5. Follow docs/WORKFLOW.md for a new cultural reel; plan first, actual hook, then raw/audio/caption/QA. The 2-second synthetic demo is not a reel and the existing pulse gate correctly marks it HOLD because too short.

## Architecture
- engine_snapshot/: exact authorized committed Dot Givemotion 0.1.9, original recipe validator and photo motion library, mux/voice/captions/QA tooling; preserved vendor licenses.
- graphics/: exact V24 Three.js + studio/timing core and scene contract. Native 3D geometry sample; kinetic DOM and photo-led template are other routes. Slides for planning/UI/demo only, not cultural static slideshow.
- studio.py: locked source check, runtime doctor, recipe plan, isolated single-worker demo/preview/full raw; no-overwrite job IDs. No arbitrary HTML input.
- studio/: ignored local shelves assets/projects/raw/reference/review/rejected/jobs; local work preserved.
- .claude/: optional original narrow skills and read-only roles. No auto hooks, external MCP, broad permissions or cloud requirement.
- SOURCE-LOCK.json: exact upstream source commit/tree/file/blob hashes.
- fixtures/: synthetic plan and original Three.js native geometry; not a real cultural output.

Alternative engines (Blender asset authoring, HyperFrames, alternative compositors) require separate verified runtime/license and matched evaluation; not installed by this project and not fallback. No guarantee of rendering speed on a laptop.

دوت المشروع الأول. هذا الاستوديو مستقل، تشغيله محلي من دون اشتراك جديد. لا تعتمد أي ريلز بمجرد نجاح اختبار، راجعه فعلياً، واكتب ترجمة عربية، واحفظ دليل الفشل.

## Actual smoke evidence
A one-time local CLI development run using the pinned runtime encoded 60 native
540x960 frames in 8.64s and ran the existing raw QA in 1.323s. Cadence, motion,
freeze and blank checks passed; pulse correctly HOLD because duration 2s is
too short. Exact MP4 hash and measured QA in evidence/NATIVE-DEMO-PROOF.json
(no media bundled). Final local source and CLI doctor/recipe plan tests were
run after small hardening changes; no duplicate native rendering. This is not
a complete cultural reel, actual Claude CLI proof, or performance on your laptop.

## Resume without re-rendering
See docs/RESUME.md. The explicit local recover command checks a v2 immutable
job's exact plan, runtime, source, staged input and artifact receipts; it
returns existing REVIEW_ONLY_HOLD evidence without rerender. One Linux
advisory lane lock across all job IDs, stale work marker fails closed.
Legacy native demo remains HOLD for recovery, no retroactive proof.

## Compact source navigation and optional cut map
- Local read-only source navigation (optional Claude skill reel-code-nav):
  tools/repo_nav/README.md. Exact committed explicitly listed public code only;
  no private worktree dumps or token-proxy hooks. Compact context is a
  navigation aid, not a measured model token or quota saving. Read full
  targeted source before modifying.
- Optional original engine-neutral cut metadata tool: tools/editor_interchange/
  README.md, exact JSON + human-readable CSV source IN/OUT/handle map,
  preserving integer native clock when rebinding declared cut source.
  No OpenTimelineIO/OTIO support claim, no NLE import, renderer or stream-copy
  qualification. Full authoritative media/receipt and licensed asset checks
  remain separate. Synthetic 11/11 tests and exact JSON/CSV fixture replay.

# Practical local workflow
## 1. Idea and allocation
Check actual shared ledger externally; don't duplicate another agent's active or published topic. This repo never edits shared ledger. Select useful verified cultural fact, primary HTTPS claim source, 3 short hooks, exact English voice script and Arabic translation. Design visible payoff by 2 seconds, distinct physical events with meaningful cuts, caption safe region. Separate scientific accuracy from visual illustration. No real-life claim from a toy animation.

## 2. Assets and routes
Owner-reviewed original imagery or verified CC0, local studio/assets/; no private images borrowed. Primary photo-led fixed motion template: hinge, pair, state, focus, macro. Native Three.js geometry route: original custom local code based on graphics/core; fixtures/demo.html shows a 60-frame native geometric test (not production). Kinetic DOM route via Givemotion timeline and fixed motions; no static slideshow. User may source vetted new assets and code; operator reviews exact code/imports and no remote network before executing. No arbitrary HTML accepted by wrapper. Other engines conditional on runtime proof and A/B. See graphics/integration/scene-contract.json.

## 3. Strict original recipe
Create studio/projects/ID/recipe.json. Exact keys id,topic,source,hook,duration,assets,beats. Original validator duration25–40s, 8+ distinct beats (prefer current owner culture25–30s), .6–3.5s each, first causal hinge/state <=2s. Each named asset has path (repo relative studio/assets or studio/projects, actual .png/.jpg/.webp), sha256, rights original_generated or CC0-1.0, review owner_rules_checked ONLY after actual view. Each beat has motion,end,title,a; hinge/pair/state distinct b, short pair labels left/right, focus/hinge rect[x,y,w,h] within x0..1080,y0..1280; optional macro pan<=100. Study fixed template engine_snapshot/scripts/motion_library.html and validator engine_snapshot/original_recipe_studio.py.
Example skeletal only (not valid until real assets, claims and all beats exist):
    {"id":"unique_topic","topic":"Meaningful fact","source":"https://primary-source.example/fact","hook":"Unexpected causal event","duration":26,
     "assets":{"before":{"path":"studio/assets/before.webp","sha256":"real SHA","rights":"original_generated","review":"owner_rules_checked"},"after":{"path":"studio/assets/after.webp","sha256":"real SHA","rights":"original_generated","review":"owner_rules_checked"}},
     "beats":[{"motion":"state","end":1.8,"title":"Short hook","a":"before","b":"after"}]}
Run:
    python studio.py plan studio/projects/ID/recipe.json
    python studio.py --runtime-dir /verified/chromium-cache preview studio/projects/ID/recipe.json --job ID-hook
Open actual raw.mp4; if weak HOLD, preserve and choose one measured improvement. New job ID. Only after operator views/approves hook, full raw:
    python studio.py --runtime-dir /verified/chromium-cache preview studio/projects/ID/recipe.json --job ID-raw --full
One active render lane on ordinary laptop. Actual frame count, native cadence, raw SHA and existing decoded motion/pulse/SSIM/blank QA recorded. Every raw result REVIEW_ONLY_HOLD, never releasable. No automatic retries.

## 4. Audio, captions, montage via existing engine
Use only verified local fixed Kokoro am_michael, real offline ASR measured word times, exact script transcript, verified physical CC0 Foley, no music. Trusted local dependencies/models required; full stages not tested in new standalone package. Commands to inspect CLI:
    export PYTHONPATH="$PWD/engine_snapshot"
    export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1
    python engine_snapshot/engine/kokoro_native.py --runtime-dir /verified/kokoro --script studio/projects/ID/script.txt --out studio/projects/ID/voice.wav --receipt studio/projects/ID/voice-receipt.json
    python engine_snapshot/engine/caption_ass.py --help
    python engine_snapshot/engine/audio_builder.py --help
    python engine_snapshot/engine/review_export.py --help
Actual tool arguments, no fake timings. caption_ass uses actual word timestamps; audio_builder measures and normalizes; mux_clock assembles raw + voice + separate ASS exact clock; mobile_review creates review export; review_export stage fingerprints, safe reuse and decoded ASR/QA:
    python engine_snapshot/engine/review_export.py --raw studio/jobs/ID-raw/raw.mp4 --voice studio/projects/ID/mixed.wav --ass studio/projects/ID/captions.ass --word-times studio/projects/ID/word-times.json --script studio/projects/ID/script.txt --model /verified/whisper-model --out studio/review/ID
No model weights bundled; no unsupported install/remote fallback. Historical batch source preserved for research, no actual channel/registry config, no scheduler or posting entrypoint.

## 5. Review and recovery
Watch every actual shot, listen full final audio. Topic, hook, visible motion, continuity, fact accuracy, rights, pronunciation/caption timing. Final 1080x1920 30fps H264 AAC48kHz, -14±.5LUFS true peak <=-1, silence<=.45s, transparent 94px safe 1–2 lines. Independent creative/rights reviews + mechanical tests, owner approval, no Sev-0, independent 85+ when required. No publishing here. Read-only reviewer reports actual checks and explicit unknowns, no fake scores.
Named job folder/receipt records actual inputs/source/output hash, errors and next action. No duplicate active job or agent overlap; no two writers. Distinct plan/reviewer may work independently, no round-robin conversations. Resume through verified stage reuse only; never overwrite prior successful or rejected work. Keep source and assets separate, only public source files in release archive.

For the local audio mixer, cue JSON is an array of physical CC0 items with
path relative to engine_snapshot, SHA256, license CC0, type physical_impact,
physical_event, at_s, gain_db. Put approved physical samples under ignored
engine_snapshot/assets/local-foley/ (no sample bundled). Use at least one
motivated cue; do not add unrelated noise to deceive silence gates.
    python engine_snapshot/engine/audio_builder.py --voice studio/projects/ID/voice.wav --cues studio/projects/ID/cues.json --out studio/projects/ID/mixed.wav --work studio/projects/ID/audio-work
After any trim, run legitimate measured ASR on the final mixed track and
compare exact transcript; use the prepared alignment helper (requires trusted
local model/dependencies, never creates synthetic timings):
    python tools/align_local.py --audio studio/projects/ID/mixed.wav --script studio/projects/ID/script.txt --model /verified/whisper-model --out studio/projects/ID/word-times.json
    python engine_snapshot/engine/caption_ass.py --asr studio/projects/ID/word-times.json --script studio/projects/ID/script.txt --out studio/projects/ID/captions.ass --report studio/projects/ID/captions.json
The local helper uses the exact existing decoder and validates word interval
and script equality; independent export ASR still required. Old external
vision execution route and original run_item entrypoint were excluded from
the source subset deliberately. No automatic service call or publish route.

## Optional advanced scene/editor handoff
Use tools/editor_interchange/edit_interchange.py to declare exact 30fps
half-open timeline and source trims/handles when working with a different
editor or source take. Review tools/editor_interchange/README.md first.
    python -B tools/editor_interchange/edit_interchange.py --plan tools/editor_interchange/sample/synthetic-plan.json --registry tools/editor_interchange/sample/synthetic-registry.json --format json
    python -B tools/editor_interchange/edit_interchange.py --plan tools/editor_interchange/sample/synthetic-plan.json --registry tools/editor_interchange/sample/synthetic-registry.json --format csv
These are invented sample metadata, not approved sources. JSON remains exact
canonical authority; CSV is export-only and neither grants render nor assembly
permission. A changed clock requires new evidence/timings; unchanged cut clock
may preserve existing verified audio/caption alignment but actual source file
and cut safety must be checked separately. No OpenTimelineIO/OTIO, NLE timeline
import or montage execution asserted.

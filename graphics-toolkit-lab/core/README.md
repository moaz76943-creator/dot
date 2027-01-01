# Dot graphics core v0.1 — original procedural primitives
Development-only visual toolkit. Three.js 0.184.0 shared in the toolkit root at vendor/sources/three (MIT license), not duplicated in this module. Givemotion 0.1.9 (MIT), Chromium and FFmpeg remain external to this module; use already vetted, pinned Dot runtime. No downloads or cloud credentials. Build neither an application card nor a publish-ready reel from the demo.

## API
- `src/timing.mjs`: absolute-time bounded progress, smooth/smoother/cubic/spring, keyframe interpolation including arrays, seeded random and exact frame clock.
- `src/studio.mjs`: CPU-compatible studio construction, three-point lighting, procedural PMREM reflection environment, material preset overrides, reusable mesh, bevel box, lathe ring, gear, instancing, deterministic camera track plus explicit renderer/dispose. Preview scales canvas with devicePixelRatio ≤1 so a half-scale browser capture avoids full-resolution software rasterization; production stays 1080x1920 when DPR=1. Three.js is the renderer; no video editor or graphic assets are downloaded.
- `../gear-reveal-core-demo.html`: two-second original procedural reveal, with absolute-time camera and rotating gear parameter controls. This is not a physically accurate gear simulation; do not use as a mechanical claim. For a different reel, write a new geometric composition and change the subject/action instead of mechanically reusing a gear.
- Givemotion integration: register `gm.onFrame(render)`; optional `window.__renderFrame(i, fps)` for deterministic hosting.

## How to reproduce locally
From dot-reels root, using the existing audited engine:
```bash
node --test graphics-toolkit-lab/core/tests/timing.test.mjs
E=dot-recovery/studio/dot-reproduction/live-engine/dot-studio-source
R=recovered-runtime
node "$E/tools/givemotion/package/src/cli.js" render graphics-toolkit-lab/gear-reveal-core-demo.html \
 --chrome "$R/chromium-141/chromium" --capture beginframe --workers 1 \
 --muted --no-cache --scale 0.5 --fps 15 -o /tmp/gear-preview.mp4
ffprobe -v error -show_streams /tmp/gear-preview.mp4
sha256sum /tmp/gear-preview.mp4
```

Evidence at 540x960, 15 fps, 30 frames, 2s: first implementation (full-res software canvas/downscaled capture) 25.3s, then scale-aware rendering and composition fix 7.5s/7.0s, **identical MP4 bytes, SSIM 1.000000**. Preview speedup 3.37x observed, not a controlled A/B. Five tests green. Visual review caught clipping and dark brass on the first render; FOV and nominal material were corrected. Two extracted frames and preview are in evidence/. The shared Three.js source reproduced the exact MP4 bytes again in 14.4s under variable shared CPU load; use the root entrypoint above (nested core-only render gives HTTP 404). The revised movement and look are development quality only; need full-res/multi-shot benchmarking, stronger lighting/material realism, independent visual review and full audio/captions/QA before the owner's publishing rule can be met.

## Next production-minded enhancements
1. Build separate macro product, transparent cutaway, fluid/particle and typography prototypes, not one universal visual template.
2. Introduce projected bounding-box/hero-safe-area assertions before expensive render. Reserve caption-safe area, not just visible screen.
3. Benchmark visually identical asset variants with DPR and instancing isolated. Compare decoded frames and pixel metrics.
4. Cache each geometry/material/environment within scene; dispose after task. No external texture or per-frame topology update. Add real PBR stock asset import only with origin/license/geometry validation.
5. Export deterministic CPU profiling per scene with preview and final-size measurements, merge only an improvement confirmed by test. Keep failed experimental scenes separate.

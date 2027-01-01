# PBR realism upgrade — development experiment
**Candidate: PASS_TECHNICAL / HOLD_PRODUCTION_VISUAL.** This is a visually improved but still stylized gear animation; not a photograph-quality model and not approved for real reels. Do not change stable core yet.

## Changes isolated in realism.mjs
- HDR-valued studio reflection panels, PMREM at 128, cooler metallic reflections with a broad warm key.
- Procedural 128×128 seeded brushed roughness/bump map, mipmaps, no external assets or per-frame topology updates.
- Independent material parameters for brass, steel, housing, pins, ring and grip. Existing mesh transforms, tooth geometry, framerate and camera are unchanged.
- Background color gradient and low-cost soft contact occlusion via radial-opacity planes behind the gears and on the floor. These are approximate artistic contact shadows, not ray-traced or physically verified. No expensive true shadow map, transmission, SSR or post-processing enabled.
- Existing engine is not modified. Geometry deliberately fixed to isolate look/performance. The cover moves offscreen by design in the reveal; post-reveal gear silhouette remains in shot.

## Verified native A/B
Same scene, camera, duration 2s, 1080×1920, H.264 yuv420p, 30fps, one CPU worker, no cache. 60 frames each, no static frames reused.
- A: 39.2s Givemotion / 41.225s wall, file 1,134,388 bytes.
- B: 43.6s Givemotion / 45.630s wall, file 1,305,552 bytes.
- Observed B overhead +11.2% engine time / +10.7% wall. Single sequential run under shared system load; cannot isolate or generalize overhead. Process peak memory not measured (/usr/bin/time unavailable). Full 30s reel <90s target NOT met/proven; this scene at measured speed would extrapolate to ~654s, but real runtime depends on content and parallelism.
- Same sequence but intentionally different pixels: SSIM comparison is indicative only, not a pass criterion.
- Review three side-by-side native-rendered pairs at 0.10, 0.40 and 1.40s. A left, B right.

## Manual critique, no made-up score
B visibly improves material separation (silver ring catches highlights; smaller steel gear reads lighter), brushed-metal surface, ambient gradient and contact shadow. It sacrifices some gold brightness. The coarse brush pattern on the cover reads striped in a close-up; floating assembly, chunky stylized teeth and lack of true contact geometry remain obvious. A texture-sensitive material preset and precision bevel geometry are next, with close shot checks (no visible UV seams/coarse banding), deterministic realism comparison and independent CPU speed optimization. No production replacement yet.

## Replay
Run from dot-reels root, using the vetted local engine:
```bash
E=dot-recovery/studio/dot-reproduction/live-engine/dot-studio-source
R=recovered-runtime
for s in gear-reveal-core-demo gear-realism-lab-demo; do
 node "$E/tools/givemotion/package/src/cli.js" render "graphics-toolkit-lab/$s.html" --chrome "$R/chromium-141/chromium" --capture beginframe --workers 1 --muted --no-cache --scale 1 --fps 30 -o "/tmp/$s.mp4"
done
```
Video pairs, frame pairs, execution logs and hashes in evidence/.

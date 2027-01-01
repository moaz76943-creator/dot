# Controlled still benchmark — dynamic quality budget
Trusted local Givemotion/Chromium, CPU, same 1080×1920 composition/camera/seed/time and 30fps, .5 capture scale (verified 540×960 PNG), three exact frame times (5/30, 26/30, 51/30). Three fresh browser contexts, opened sequentially. Host `performance.now()` surrounding openComposition/seek/capture; timings are wall clock, not virtual scene time. Browser init includes startup, PMREM and opening the composition; cold first seek/capture includes shader/raster initialization. Three stills per preset, not a full video; not enough samples for confidence intervals or universal budget thresholds.

| Quality | Top vertices/body tris/bubbles | Init ms | Frame 5 cold seek+capture ms | Frame 26 warm ms | Frame 51 warm ms | Warm mean ms |
|---|---|---:|---:|---:|---:|---:|
| Preview | 193 / 64 / 28 | 521.888 | 1606.214 | 188.846 | 172.481 | 180.664 |
| Balanced | 385 / 96 / 48 | 372.543 | 1296.704 | 188.630 | 191.138 | 189.884 |
| Detail | 641 / 128 / 72 | 429.436 | 1230.881 | 208.500 | 204.972 | 206.736 |

All 9 captures succeeded; no page errors. Preview warm mean observed 4.86% lower than balanced; detail warm mean 8.88% higher. Cold timing goes in the opposite order; startup/shared load dominates, so no universal performance claim. Warm timings include seek+capture, no FFmpeg encoding or full-reel extrapolation. In balanced warm samples, seek ~3–5ms vs capture ~183–188ms: screenshot/raster dominates this primitive at tested size.

## Actual visual comparison (left preview / center balanced / right detail)
At 0.17, 0.87 and 1.70 seconds all levels are legible and satisfy the same framing/visible liquid rise. Preview not indistinguishable: fewer bubbles and more angular base outline; balanced has good middle density. Detail has slightly smoother contour and denser field, but visually busier rather than automatically better. ROI x=100 y=245 w=340 h=500 SSIM relative to balanced (intentional bubbles/geometry differences, not equivalence criterion): preview 0.975230 / 0.966020 / 0.966117; detail 0.980786 / 0.963223 / 0.960905. No quality score invented.

## Recommended rule within this specific lab (not production default)
- Preview for preflight/distant compositing shots where sparser bubble density and base facets are acceptable.
- Balanced for ordinary hero-scale liquid shots, given modest measured warm cost and visual density.
- Detail only when more bubbles or slightly better edge tessellation improves the particular scene and the extra cost is justified by actual frame review. The test did not prove it is aesthetically superior by default.
- Select and lock the preset in the shot recipe before rendering; do not dynamically change the instance count mid-shot (avoids popping). No general automatic fps/time budget thresholds; validate with more alternating trials at target resolution/scene.

Replay from toolkit root using trusted, pinned existing local renderer:
```bash
E=../dot-recovery/studio/dot-reproduction/live-engine/dot-studio-source
R=../recovered-runtime
node core/effects-lab/bench-stills.mjs "$E/tools/givemotion/package/src/render.js" "$R/chromium-141/chromium" liquid-effects-demo.html /tmp/dot-liquid-preset-bench
```
Artifacts remain in /tmp due workspace disk limit. Raw timings JSON SHA 15b9e674a0b42abe3eca7e3f3fa5e36e7aa78658408dc2b3c20786e8ee3b93c7. Comparison strips (exact frame 5/26/51): SHA b153b40df7ddcd714cc79afcde0c998057a95533ca274bd614e2e569c8cbe4b1 / f89ac56c71c735dabbb04df4b153fd8f3182cbe784bc2e78d33fdf6c336fcf52 / b2d0fa8964283ad4b8be10a4b68340fe23e828029326d05e85ea0a47e2fa7b00. Development only.

Portable evidence: `evidence/preset-measurements.json` and `evidence/compare-26.png` (205,147 bytes, original). The latter confirms hard, straight artificial glass reflection strips and no plausible refraction. This quality is useful for simplified explanatory motion, not realistic product close-up graphics. The budget decision cannot solve these material/lighting limitations.

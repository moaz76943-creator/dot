# Glass material realism/cost lab (isolated, not production)
Goal: replace a cheap alpha cylinder with straight hard highlights from synthetic strips with a thick curved reflective/transmissive material using the existing trusted Three.js runtime. Same 1533 vertices/2880-triangle lathe geometry, camera, animate only two background rods through the same timeline, same shared studio lighting and scene. Thick floor, rounded profile, glass lip, same metal platform; alpha has extra reference strips only. Original source; no asset generation or downloads.

- A: Alpha MeshStandardMaterial with fixed transparent opacity + artificial reflection strips, no actual refraction.
- B: MeshPhysicalMaterial nonmetal, transmission .96, thickness .14 scene units, IOR 1.47, roughness .065, clearcoat .22, attenuation tint; transmission target resolution scale .5. Screen-space Three.js refraction approximates light through a surface; not physically accurate ray tracing through both glass/liquid interfaces.
- C: same physical material, scale .25 for reduced sampling cost.
- Warm/tinted studio HDR-valued reflection panels + 128 PMREM, common across modes. Ground plane and base support plus approximate contact shadow. The teal liquid is intentionally an opaque dummy to isolate the glass effect, not transparent physically simulated water.

## Verified controlled test
3/3 Node tests: valid material settings and bounded finite identical lathe geometry, explicit render scale check. Six actual PNGs: 2 stills per mode, frames 9 and 45 (0.30 and 1.50s), same 30fps clock, 540×960 capture from 1080×1920 comp scale .5, one browser per mode, no GPU, same trusted runtime. No page errors. Host wall timings:

| mode | Init ms | Frame 9 cold seek+PNG ms | Frame 45 warm seek+PNG ms |
|---|---:|---:|---:|
| Alpha | 921.902 | 2531.728 | 214.486 |
| Physical half | 617.074 | 2157.452 | 400.821 |
| Physical quarter | 588.221 | 2214.740 | 357.085 |

One warm sample per mode; startup/workload noise means no universal performance guarantee. In this observed run half transmission added 86.9% warm overhead vs alpha, quarter +66.5%; quarter ~10.9% faster than half. No encoding/render full reel inference, no memory measurements.

## Manual visual inspection and gate
Both transmission modes show appreciably more rounded continuous reflections and displacement/blur of the rods behind the glass compared with obvious straight strips in A. Half clearer than quarter; quarter appears excessively frosted. But glass still reads cloudy acrylic rather than premium clear glass, lacks physically convincing multilayer refraction/specular detail. Opaque teal cylinder is not a realistic liquid and its bottom intersects the curved inner floor, leaving a visible teal band around the exterior base; this is a serious geometry defect and a production blocker. Fix by rebuilding the liquid volume with a rounded internal profile and verified containment/meniscus before another visual test, then tune roughness and thickness at the chosen resolution. Do not claim the current demonstration fixes liquid simulation. No further frames were rendered after the six-sample limit.

Verdict **PASS_MATERIAL_TEST_AND_OBSERVED_IMPROVEMENT / HOLD_PRODUCTION**. Do not activate the costly transmission settings as whole-frame/per-shot defaults based on this measurement. Alpha remains the cheaper simplified explanation option; half transmission only a candidate for selective hero close-up following corrected geometry, independent visual checks, repeated benchmark and rendering budget. Quarter detail is rejected for premium hero shot because blur; may be tested separately for small background glass, not automatically accepted. Stable core and previous liquid demo unchanged.

## Replay
From toolkit root:
```bash
node --test core/glass-realism-lab/glass.test.mjs
E=../dot-recovery/studio/dot-reproduction/live-engine/dot-studio-source
R=../recovered-runtime
node core/glass-realism-lab/bench-stills.mjs "$E/tools/givemotion/package/src/render.js" "$R/chromium-141/chromium" glass-realism-demo.html /tmp/dot-glass-bench
```
Portable actual comparison at frame 45 (left: A, middle: B, right: C) **evidence/compare-45.png** 229,821 bytes, SHA256 70012b93b55c0c68bde8c99673334bef5629dcf7353550f0c2337debfd48b242. Measurements JSON SHA256 893e9da29a76f95d5203a9e6787d12fca43d55ca2c42ae5137264fd83452ada3. Frame 9 compare in /tmp only, SHA256 15f65d11890a9d5b3fad33e8f04b7f49cd895efa2ec24f00d8c452612c9613c4.  

# Parametric liquid effect subsystem
Small original CPU-friendly 3D subsystem, distinct from gear studies. API: `createLiquidEffect(parent,{effect,quality,seed})`; returns `{group,seek(t),settings,geometryStats,dispose()}`. Effect choices: rising liquid or surface pulse; quality presets preview/balanced/detail; absolute-time seeking in a 2-second nominal window. Geometry creation occurs once. The moving top uses a deterministic bounded vertex shader; wave fades at radius to avoid an open seam. One InstancedMesh for fixed-count bubbles; seeded parameters and exact absolute-time matrix evaluation, no per-frame topology or network. Transparent shell and analytic curved reflection strips mimic glass, not true refraction. The opaque top and transparent side emulate liquid; neither CFD nor actual pressure/flow/volume is simulated.
 
Verified budgets from created geometries: preview 193 top vertices, 64 body triangles, 28 bubbles; balanced 385,96,48; detail 641,128,72. Other geometry includes shell, base, rim, shadow and two narrow reflection strips, so counts above are not whole-scene triangle counts.

## Test and actual visual audition
```bash
node --test core/effects-lab/state.test.mjs
E=../dot-recovery/studio/dot-reproduction/live-engine/dot-studio-source
R=../recovered-runtime
node "$E/tools/givemotion/package/src/cli.js" snapshot liquid-effects-demo.html --chrome "$R/chromium-141/chromium" --times .15,.85,1.7 --scale .5 --cols 3 -o /tmp/dot-liquid-effect-v3-strip
```
4/4 Node tests: bounded fixed quality presets, seeded reproducibility, out-of-order seek same exact instance matrices, bubble full sphere containment vertically and bounded radial centers, cleanup. Three actual sampled stills at 0.17, 0.87, 1.70s. First audition bubbles hidden behind liquid due transparent body depth writing; corrected draw order/depth write and modest reflection strips. Additional boundary test corrected low-level bubble tips. Final strip visually inspected: level progression clear, bubbles visible, no clipped vessel. Still stylized low-poly look (not photorealistic; synthetic reflection strips visible; surface normals do not represent physical waves), so **PASS_TESTS_AND_VISUAL_AUDITION / HOLD_PRODUCTION**. Only rising effect was visually sampled; pulse tested as deterministic state but needs own visual audition before real use. No full video rendered, no speed/bitstream claim.

Three-frame visual evidence: evidence/rise-three-frames.png SHA256 d34fa2962ae4ea798eb73a150700b32ad8237aebac03460741df7ad56b91e6c0. Stable core and A/B/C unaffected.

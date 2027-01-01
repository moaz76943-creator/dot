# One targeted neutral-road correction — C
B night treatment remains negative control. A/B source, captures, pins unchanged. New temporary C fixture derived from exact pinned B scene; changes materials/lighting only, no new terrain/guardrail/vehicle geometry, no camera/traffic/point-light changes. One new actual still at frame45 /1.50s, 540×960. 3/3 new standalone tests PASS.

- 256² map, repeats [32,3], neutral grayscale albedo contrast compressed to 40%, base intensity ~60, normal scale .13. Finer aggregate and much less coarse blotch. More memory than B 128²; mipmaps enabled, no painted striping.
- Balanced cool/neutral lighting hemi1.5/key2.4/fill1.5, neutral sky/fog (same B near/far), brighter terrain material only. Brake lamps remain original emissive/point source.
- Existing B W-rib rail/posts material changed to coated metal with less metalness and visible neutral diffuse reflection, same exact geometry.

Actual cold single seek+PNG C 1727.221ms (init 757.605ms), vs baseline685.663, B978.750ms; ~2.52× baseline /1.76× B in one non-isolated cold observation, not warm render cost or full video inference. No page errors. Same red-threshold proxy A585/B734/C580, near baseline lamp visibility; not a true lamp mask. Same approximate road crop grayscale mean/std A49.43/29.43, B26.88/21.63, C71.39/27.55. This crop includes possible non-road pixels.

Manual review of matched A/B/C stills: C neutral gray and much better visibility than dark brown B, less visible aggregate blotch, clear marked lane and readable actual brake lamps. Vehicles still toy-like (unchanged), road corridor still sparse/flat, C road looks somewhat too light/washed, rail visually thin/faint vs the baseline structure (its geometry from B), bottom near car still clipped. Compared with original baseline, realism not demonstrably better, only B readability corrected. **HOLD production**; don't spend more on this scene without actual vehicle/road environment framing/asset improvement. No full reel.

Replay:
```bash
node --test core/road-environment-lab/neutral-road.test.mjs
python -B core/road-environment-lab/prepare_neutral.py /tmp/road-fixture-fresh /tmp/road-neutral-fresh
E=../dot-recovery/studio/dot-reproduction/live-engine/dot-studio-source
R=../recovered-runtime
node core/road-environment-lab/bench-neutral.mjs "$E/tools/givemotion/package/src/render.js" "$R/chromium-141/chromium" /tmp/road-neutral-fresh /tmp/road-neutral-stills-fresh
```
Original A/B/C compare retained only in temp (/tmp/dot-road-neutral-still/ABC-45.png SHA d8c6f554adcf46692de00c1c0bb6ceef1f4a1864c5e6d0902424024da3008713). Portable compact C review JPEG and exact timing/source pins in evidence. Actual source proof remains untouched; no new full render.

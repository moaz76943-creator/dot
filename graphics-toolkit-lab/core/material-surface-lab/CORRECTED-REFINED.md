# C and D correction, with shared camera adapter
A/B remain unchanged as negative evidence. No full videos.
 
## C (two actual stills, previous cycle)
- Separate planar/cylindrical tangent charts (nonindexed UV vertices, identical triangle geometry and normals), unwrap seam on cylindrical triangles, reduce steel normal scale to .115, anisotropy off, roughness .43. Ceramic .70 normal scale, slightly warmer matte, FOV48 (wider than previous 38). 3/3 standalone tests passed.
- Actual stills reviewed at frames 9 and 45, same timing, 540×960. Disappearance of radial spokes and obvious banding on top; fine parallel turned-metal lines on side, visually credible metal; ceramic appears wrinkled/coarse rather than subtle matte. The actual ring is **still left clipped**, because manual FOV48 change insufficient. C is negative framing evidence and HOLD. Init 787.363ms, cold seek+PNG 1852.938ms, warm 261.711ms versus B 200.610ms (+30.5% observed one sample, no robust speed claim). Image evidence/corrected-B-C-45.png (275981B, SHA fc06a28352f023c4e2ac801c98cd7f307b3e3766a6c093334677c133f7f026c5); corrected-measurements.json SHA 7fb1171760d31225d902a75ad45dd4f1a88d1bcbe168a7785a0fc7df1bf64159.

## D (one actual worst-frame still)
Use existing shared `core/camera-lab/camera.mjs` planCamera/poseAt and `core/camera-visual-lab/adapter.mjs` applyPlannedPose, actual AABB from product mesh bounds instead of separate planner. `framing.mjs` verifies exact product vertices on 61 absolute-time frames. C projection min/max NDC X -1.149/+0.965, FAIL. Manual candidate FOV56 target x -0.20: X -0.889/+0.884, exact 5% margin passes, not used as an untested camera replacement; shared planner chooses conservative base 6.934, actual subject bounds -0.690/+0.683 (Y -0.254/+0.235), all 61 samples safe. Worst 60 (nominal closure); actual last renderable frame 59 used. 3/3 projection tests PASS.
- Ceramic normal strength .28, no roughness map, constant roughness .75, softened direct light intensity .82. No extra pass. Steel UV/material corrections retained. Actual 540×960 frame59 reviewed: both objects comfortably within frame (C clipping gone), radial spokes absent, steel reads turned metal, ceramic reads matte with restrained texture; no photographs or generated artwork. Still stylized, subject occupies modest central width and excess upper space, not premium independent hero/final quality. Conservative AABB plan may be too wide; only one still inspected. No proof of full-motion frame quality.
- D init 793.317ms; only cold seek+PNG at frame59 1908.771ms; no comparable warm timing or production speed conclusion. D visual correction is useful but **HOLD PRODUCTION** until independent quality and performance validation. Compared C/B at near-end still, not exactly same D time because requested worst predicted valid frame.
- Code uses no production or upstream changes; only one D still, preserved evidence/refined-59.png. Raw timing/projection stats evidence/refined-measurements.json.

Replay:
```bash
node --test core/material-surface-lab/framing.test.mjs core/material-surface-lab/corrected-surface.test.mjs
E=../dot-recovery/studio/dot-reproduction/live-engine/dot-studio-source
R=../recovered-runtime
node core/material-surface-lab/bench-refined.mjs "$E/tools/givemotion/package/src/render.js" "$R/chromium-141/chromium" material-surface-refined-demo.html /tmp/dot-material-refined
```

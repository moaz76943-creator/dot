# Deterministic non-glass microtexture lab
Original seam-periodic seeded 2D height field, normal maps and roughness maps only (no painted albedo stripes, no text, no external images). Smoothperiodic lattice noise, directional sampling for steel, mixed finer/coarser scale for ceramic; central differences produce normalized tangent-space normal vectors, mipmapped repeat texture. CPU-only generation, sizes explicitly limited to 64/128/256, fixed seed. PBR presets: nonmetal matte ceramic, high-metal brushed steel with lightly anisotropic physical material. 256² RGBA roughness+normal combined 524,288 bytes per material before mipmaps/driver overhead. Geometry (lathe bearing and open ceramic cup) created once; smooth cyclorama and approximate soft grounding contact planes, existing shared reflection studio, no extra render pass/transmission.

## Verified controlled proof
4/4 standalone tests PASS: seed byte equality, changed seed difference, bounded input, nonflat unit-vector quantization, PBR material parameters/no albedo image, identical finite geometry. 2 actual stills per mode, same geometry camera and environment, 540×960 capture, frames 9/45 (0.30s/1.50s) at 30fps. No page errors. Products: bearing 2688 triangles, cup 3456 triangles; same geometry in both.

| mode | init ms | 0.30s cold seek+capture ms | 1.50s warm seek+capture ms |
|---|---:|---:|---:|
| Plain |526.573|2010.514|215.466|
| Procedural |542.137|1913.964|200.610|

One warm still per mode in fresh browser contexts under shared CPU load. Observed procedural warm seek+PNG ~6.9% lower, but not a controlled repeated speedup or full video timing; cannot conclude faster production. No encode/full reel/memory inference.

## Visual review: negative control, HOLD
At both times the camera is too tight and crops the left ring and right cup. The same geometry is used in both variants. Grounding and sweep backdrop are clean compared to hard horizon. The improved preset does **not** produce a convincing brushed steel hero: the bearing top develops harsh radial-spoke/moire-like highlights and visible side bands (UV/anisotropy mapping and normal variation interact). This is not a painted texture, but is visually undesirable. Ceramic microtexture is barely visible at this capture size; cup remains a smooth stylized shape, not realistic material proof. Do not use procedural preset in production. Next correction: widen composition, separate planar annulus vs cylindrical UV/tangent orientations, sample a subtle lathe-machined circumferential normal field with lower strength and no excessive anisotropy, improve ceramic skin/material lighting, compare fresh corrected candidate against this negative example. No untested fix claimed. **PASS_NUMERICAL_AND_STILLS / FAIL_VISUAL_HOLD_PRODUCTION**.

Replay, toolkit root:
```bash
node --test core/material-surface-lab/surface.test.mjs
E=../dot-recovery/studio/dot-reproduction/live-engine/dot-studio-source
R=../recovered-runtime
node core/material-surface-lab/bench-stills.mjs "$E/tools/givemotion/package/src/render.js" "$R/chromium-141/chromium" material-surface-demo.html /tmp/dot-material-surface
```
Portable original compact negative comparison frame 45 in evidence/compare-45.png (204,537B SHA256 56b81b209b1bee126d76fdb5a0fdea6bf21a941e2a2bf54b458843176e6d3797), raw timing JSON evidence/measurements.json SHA256 18ef75bd1db9e89c5303483616ab2ebdcf5a6a3f69a72c26e4da515d82d797d4. Frame 9 comparison only in /tmp, SHA 0eec99cd702d416d79e040e15eb4a2965bb165b560be70c09f5969d33bb85932. No stable engine changes.

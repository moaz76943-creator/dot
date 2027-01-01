# D refinement — fix liquid containment without altering A/B/C negative evidence
Same trusted runtime, same vessel geometry/camera/studio environment, same background rod motion, crop and 30fps timing as original B. Two stills only. A/B/C files and comparison evidence remain untouched.

## Root fix
- Replace cylindrical proxy whose bottom intersected glass with rounded, closed lathe profile sharing glass coordinate origin. Piecewise-linear exact inner-wall envelope measured from original vessel profile. All 16 control vertices, 100 interpolated points/edge and generated lathe mesh vertices tested inside wall with ≥.01 clearance (floating tolerance 1e-6). Surface curved into an inward raised meniscus; low-radius rounded lower body fits inner bottom, no exterior band.
- Glass changed from roughness .065 → .018, transmission .96 → .985, thickness .14 → .085, attenuative tint lightened; same .5 transmission target. No fake straight reflection strips; no extra clearcoat highlights. Shared studio lighting intentionally unchanged so comparison is useful.
- Water remains an opaque, pale reflective PBR proxy (not water optics) to avoid unsupported nested screen-space transmission artifacts. Meniscus is a real mesh, not a physically simulated fluid or verified Fresnel/absorption solution.

## Verified outcome
3/3 new unit tests PASS; original A/B/C material tests unchanged. Actual 540×960 stills at frames 9 and 45 (0.30/1.50s), both no page errors. D init 612.718 ms; cold seek + PNG 2600.682ms; warm seek + PNG 524.213ms. Prior B warm 400.821ms, observed D +30.8%; versus A alpha 214.486ms, D +144.4%. Different isolated browser runs under shared workload and one warm still per variant; not a robust controlled runtime inference. No full video, memory or encoding measure.
- B left vs D right actual frames visually reviewed at both times: prior turquoise band under glass is gone, more visible rounded clear base, contained upper edge, background rods a little sharper and strong curved reflection remains. D still milky/opaque liquid and glass slightly frosted, with a small amber specular/refractive color speck near the base at some times. **Not premium realistic water/glass yet** and higher cost.
- Corrected geometry accepted as reusable bounded technique; D as production material is **HOLD** because quality still below target and too expensive for default use. Next meaningful step would be verified nested optical technique/material with substantially cheaper selective rendering, not simply more gloss. Do not activate B/C/D globally.

Replay:
```bash
node --test core/glass-realism-lab/refined-glass.test.mjs
E=../dot-recovery/studio/dot-reproduction/live-engine/dot-studio-source
R=../recovered-runtime
node core/glass-realism-lab/bench-refined.mjs "$E/tools/givemotion/package/src/render.js" "$R/chromium-141/chromium" glass-refined-demo.html /tmp/dot-glass-refined-bench
```
Portable original B/D frame 45 compare in evidence/refined-B-D-45.png (213344B SHA256 ff3a0f2cb9e6a0fa7813b54500ea142052b0698c1c11a579ec98cea2bfee9e58). Frame 9 compare only /tmp/dot-glass-refined-bench/B-D-9.png (SHA256 0e9c269f7217109cb8356a0bd06a1b89370e6267bb1295f90f0e09c7dda8c74f). Raw timing JSON evidence/refined-measurements.json SHA256 6cb707ae4c5cc8b91529ef642e2d04125f4ce654025e9f4f257e5410d348b16e. No stable engine, prior liquid demo, or remote changes.

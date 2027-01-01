# Bounded procedural road surface and environment lab
Original reusable source, no external assets, no model/GLB, no video generation, no spend. As a lab it is **not** a road engineering/safety simulator.

## API
- generateRoadMaps({size,seed,kind}) gives bounded periodic 64/128/256 scalar normal/roughness/albedo maps. Asphalt coherent coarse/middle/fine aggregate, low contrast, independent roughness seed; no single-pixel noise or road markings baked. Normal vectors from periodic finite differences, normalized, texture mipmaps to reduce alias risk. Paint is a separately generated nonmetal map/material, actual lane geometry stays separate. roadMaterial() bounds UV repeat [.1,40], provides material metadata/disposal. At 128, maps total 196608 bytes before mipmap/driver overhead.
- guardrail(parent,points,options) creates bounded swept ridged W-inspired open surface along a 2D path, 8..96 segments, 2..24 instanced posts. Visual geometry only, not a complete engineered thickness/strength/support structure. No arrows.
- roadLighting(scene,{preset:'day'|'night',replaceLights}) adds 3 actual lights (hemisphere/key/fill), background and fog, optional explicit replacement. Defaults are lab color/depth choices, not calibrated photometry. Five standalone tests PASS: exact seeded bytes, normal/map bounds, mipmaps/paint separation, finite rail/post budget and light replacement/fog.

## Actual matched traffic still, negative-control A/B
The authorized local review source is the reveal hook (source hashes in evidence/source-pins.json). prepare_pair.py explicitly verifies exact 6 source blobs and copies into a fresh local fixture; no original render or source touched. It reuses the same Three module and local state/camera logic. Baseline HTML/scene/state copied byte-for-byte. Refined scene replacements only: PBR asphalt + paint, shoulder shade, night sky/fog & ambient/directional lights (dynamic original brake PointLights retained), scaled W-profile rails/posts, matte terrain under road. Car geometry, paint, brakes, state and camera logic unchanged. Night fog near/far overridden to 18/60 for traffic scale. Combined environment treatment, not isolated material-only causal A/B. Compared exact same frame45 t=1.50s (final reveal camera), two actual 540×960 browser stills through existing trusted runtime, no page errors.

| mode | Init ms | Cold seek+PNG ms |
|---|---:|---:|
| Baseline | 764.456 | 685.663 |
| Refined night | 350.419 | 978.750 |

Observed refined cold capture +42.7% in one sample per mode. Startup differences and shared CPU load vary; no warm throughput or video render estimate. No full reel produced. Actual visual review: baseline noisy but clearer; refined coherent road less noisy yet reads dark brown/blotchy rather than neutral asphalt, night tint makes car colors and W-rail hard to read, ground does little to improve empty-world context in the narrow road shot. Brake lamps remain prominent. Red-pixel proxy whole frame (R>135 G<75 B<75 R>2G) baseline 585/518400, refined 734/518400. Not a true brake-lamp segmentation. Approximate same road crop x95 y630 w45 h120 grayscale mean/std baseline49.43/29.43; refined26.88/21.63. Crop may include lane/object pixels, not pure sample mask. Actual camera still crops near car at bottom, and title/caption reserved area not verified (no titles or captions on still). **PASS_NUMERICAL_AND_MATCHED_STILLS / FAIL_VISUAL_HOLD_PRODUCTION**. Do not apply night variant to production. Next targeted correction: neutral/twilight palette and stronger fill (keeping brake visibility), reduce low-frequency asphalt variation/warmer tint, brighter physically grounded rail via verified PBR environment, add plausible landscape context only in separate creative test, fix existing car realism and title/caption reserve separately. Use matched one-variable controls where feasible. No actual correction beyond this pair claimed.

Replay from toolkit root (authorized exact source only):
```bash
node --test core/road-environment-lab/road.test.mjs
python -B core/road-environment-lab/prepare_pair.py /path/to/approved/exact-traffic-source /tmp/road-fixture-fresh
E=../dot-recovery/studio/dot-reproduction/live-engine/dot-studio-source
R=../recovered-runtime
node core/road-environment-lab/bench-pair.mjs "$E/tools/givemotion/package/src/render.js" "$R/chromium-141/chromium" /tmp/road-fixture-fresh /tmp/road-stills-fresh
```
Original preview/source pins unchanged after pair (including original reveal MP4 SHA 74349164b9fffe6cf508580146689f5a2453ba4aa3decbcdde5f7e6f1757ed11), source not copied to toolkit. Actual comparison PNG in temp only, SHA 14874c04fd234b871801cf884a55d63cc0056df78ab3dad88487afa47a60b11b. Compact review JPEG evidence/review-45.jpg 169105 bytes SHA 979571da19f2884b784b8eb031765d7b6a5713136e85461ba82d95d2465f95f5 (compressed, not original pixels). measurements.json SHA adcd209a1d27831bbe012a11c5523f5a0020cb2211ab47b71b968d471cf33647; source-pins.json SHA 34114c6337c5e0869db6882cb0c09177f0ba3d5e68297203d2b48f4dbae091d6.

# Precision geometry and contact study — C audition
Separate from stable core A and shading experiment B. Existing B enhancement is reused, not copied. Root entry: `gear-realism-v2-demo.html`. No external tool install; RoundedBoxGeometry from shared Three.js MIT examples, already pinned in toolkit.

## Visual corrections
- Involute-inspired 20° pressure-angle profiles sampled at fixed radii, with common module calculated from actual shaft centers and tooth counts, precision ring/hub details, and smaller bevels. Tooth-angle phase and opposite angular velocity ratio 24/18 use the same absolute-time timeline. This is a visual spur-gear illustration, not verified exact involute contact, strength/tolerance, or physical simulation.
- Use shared RoundedBoxGeometry with rounded 5-segment edges instead of planar corner bevel facets.
- Base rail and two feet bridge the previous visual gap to the floor. Floor-shadow approximation from B remains. No external or procedural real-world safety claim.
- Replace visibly striped 128² material pattern with fine 256² grain, lower bump amplitudes, constant roughness for painted cover, brighter gold and steel.
- Same 2-second cover-lift reveal, camera and sample times. Cover leaves the frame intentionally; gears remain within shot. No further scene or argument is added.

## Initial frame audition
Three still frames (0.10, 0.40, 1.40 seconds, before native render), reviewed visually. Gear edges are rounded and finer; colored metal and silver hub are distinct; cover stripe artifact no longer obvious; support connects geometry to floor. Still stylized rather than photographic, lacks true physically verified shadows and hardware detail. Source-level consistency plus preview accepted as reason for one native run, not publication approval.

## Native render proof
A (baseline) 39.2s, B (shading candidate) 43.6s, C (precision candidate) 47.1s Givemotion render time. C wall 49.037s, 60/60 frames, zero static reuse, 1080×1920, 30fps, 2s, H.264/yuv420p, 1,231,900 bytes. +8.03% engine render time vs B (+20.15% vs A); shared CPU single sequential runs, not rigorous benchmark isolation. No full reel speed target claim. Compare actual native frames at t=1.40s in `evidence/ABC-native-1.40.png` (left A / middle B / right C). C's improved tooth shapes, rounded case, hub highlights, supported base and subdued texture are clearly visible. Potentially useful as a development candidate, but still schematic-looking in the ordinary sense because the objects are extremely simplified; not photograph-quality. Full production quality, exact gear mechanics, independently evaluated contact shadow quality and translation/audio/caption gates remain unverified. Stable A/B untouched.

Verdict: **PASS_NATIVE_AND_VISUAL_IMPROVEMENT / HOLD_PRODUCTION**.

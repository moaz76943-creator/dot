# Reusable articulated mechanical rig — original hierarchy + absolute seek
A non-human ordinary industrial vacuum transfer module, not a character, story video, weapon, or robot face. It lifts a simple machined payload from one grounded dock, turns, and lowers it onto another dock before retracting. The example is illustrative kinematics, not machine design/safety/engineering validation.

## Reusable motion contract
- Named hierarchy baseYaw → shoulder → elbow → wrist using ordinary Three.js Object3D groups. No skin/bone asset downloads. Geometry primitives reused; one fixed scene, direct absolute-time evaluation instead of an accumulated animation mixer.
- Four named joint limits (radians) and analytic two-link IK rejecting unreachable targets. Wrist automatically compensates shoulder+elbow so circular vacuum head stays vertical. Clip map idle, approach, lift, turn, reveal, retreat reusable by name/progress. Smootherstep interpolation of reachable target poses, deterministic seek each call.
- Payload world position tied to the computed wrist only between pick and place; otherwise exact stationary source/dest coordinates. Docks and payload heights derived from same contract. Contact is a stylized event, not fluid vacuum simulation. No physics, collision solving or real industrial safety claim.
- Shared PBR studio contrast rig/PMREM, uncoated metallic joints, matte dielectric links, cyclorama and approximate contact shadows. No baked highlights, no external models. Actual moving hierarchy bounds sampled at 61 times into existing shared camera planner; projected mesh vertices at all 61 samples verify framing. Not an independent camera solver.
- 7/7 tests: named clip reuse/immutability; joint limit and unreachable target rejection; random/reversed seek; continuous pose+payload positions around all clip joins; attached payload follows wrist and exact source/destination; actual named Three hierarchy world transform and vertical wrist; shared camera and actual projection.

## Actual visual proof
3 browser sampled PNG stills at .5 render scale (540×960) frames 5/32/57 (0.17,1.07,1.90s) through trusted existing Givemotion/Chromium. No full video. Source still shows vacuum head approaching payload; middle shows payload clearly lifted and moved during base rotation; destination shows payload set on right dock and head retracted. Visual action is coherent without words, faces or arrows. No crop observed; analytical actual projected NDC range X -0.713..+.711, Y -.249..+.245, all 61 samples pass. Plan conservative: camera base ~7.522, subject occupies about quarter vertical frame and excess empty space, visual still stylized not high-end cinematic ad, central pose end-effector occlusion possible from current angle. No complete motion playback, no speed measurement, no physical collision proof. **PASS_RIG_TESTS_AND_VISUAL_STILLS / HOLD_PRODUCTION**.

Next: isolate closer but safe shot of joint/load detail, dynamic occlusion/framing and collision-clearance proof, longer meaningful scene choreography with exact mechanical constraints, independently checked surface realism, time budget. Do not claim matching a cinematic reference yet.

Replay from toolkit root:
```bash
node --test core/rig-motion-lab/rig.test.mjs
E=../dot-recovery/studio/dot-reproduction/live-engine/dot-studio-source
R=../recovered-runtime
node "$E/tools/givemotion/package/src/cli.js" snapshot rig-motion-demo.html --chrome "$R/chromium-141/chromium" --times .16,1.05,1.9 --scale .5 --cols 3 -o /tmp/dot-rig-motion-strip
```
Portable 3-pose sheet evidence/three-pose-strip.png, 169282 bytes SHA256 4f753c79a39943375d279c9ab70b69a85110bd5da10cb121812a39f4293274da. Other image samples only /tmp. No prior/stable modules changed.

# Deterministic causal particle-cue lab

Original MIT, no additional rendering framework. Intended for readable visual
flow clues attached to an actual demonstrated event, such as an illustrative
airflow or liquid trace. Not decorative confetti/fireworks, music, actual
fluid dynamics, quantitative physics, rendered evidence or production use.

## Official candidates reviewed

Versions below are the package declarations at exact observed official Git
HEAD commits (not a fresh package install or proof of a stable release).

| Tool / pinned official source | Local status / decision |
|---|---|
| [PixiJS 8.24.0](https://github.com/pixijs/pixijs/blob/faa85b9db4656c4cfcca7ad21a2d0049b18ff85b/package.json), MIT | Existing capabilities/audit discusses candidate but no qualified local runtime. [ParticleContainer](https://pixijs.com/8.x/guides/components/scene-objects/particle-container) separates static and dynamic properties. This is a meaningful benchmark concept, not proven on CPU SwiftShader; another WebGL renderer/scene graph overlaps Three and Givemotion. HOLD runtime until equivalent measured A/B. |
| [tsParticles engine 4.6.0](https://github.com/tsparticles/tsparticles/blob/814efd3b661df2e0594168430926331ff753a0e6/engine/package.json), MIT | No selected local source/runtime identified. Browser animation/plugin bundles and interactive/background effect emphasis; existing liquid/window cues and Three already cover simpler needs. Absolute-time rewind/replay not established. HOLD runtime; no decorative preset acquisition. |
| [Motion 15.1.0](https://github.com/motiondivision/motion/blob/50300ac431f071ce3cc063a16f4712bcbac0e99f/packages/motion/package.json), MIT core | Current Anime/source and timing/placement labs already handle spring/ease/absolute timeline. React/DOM gestures/layout animation is not a current gap. Motion+ paid features separate and excluded. HOLD new runtime. |
| [Motion Canvas core 3.17.2](https://github.com/motion-canvas/motion-canvas/blob/7b91435c301d530351dcf5ebb91dd139c002e405/packages/core/package.json), MIT | A separate animation/editor/renderer workflow; existing Givemotion + Three + timeline contracts already cover native render. No local qualified runtime. HOLD; no second renderer. |
| [Lottie-web 5.13.0](https://github.com/airbnb/lottie-web/blob/bede03d25d232826e0c9dca1733d542d8a7754fb/package.json), MIT | Exact current HEAD matches existing upstream-audit/quarantine-effects/lottie-web (12 selected inert source/license files, no player execution). Original path math already addresses deterministic 2D path cues. No duplicate acquisition; full player remains HOLD. |

Official repository HEAD and package metadata checked on this date. No
third-party source, npm package or docs bundle installed/executed/copied for
these candidates. License metadata is not a complete dependency/distribution
audit. No vendor claims of high GPU FPS are accepted as CPU evidence.

## Actual original data adapter

Existing liquid and window labs have subject-specific bubbles/droplets and
Three has an instanced-mesh path. This lab adds only generic event-anchored
bounded cue state, separate from rendering and timeline placement.

- Pure `prepareCue(input)` takes immutable bounded data: exact 30fps total
  frame count, seed, particle count (max2048), startFrame, emission span,
  uniform lifespan, origin/jitter, velocity/jitter, acceleration, scale and
  fade intervals, explicit maximum live population. Values are declared
  illustrative scene-local units. Seeded initial data generated exactly once.
- Birth frame = start + floor(index * emitFrames / count).
  Lifespan half-open [birth,birth+life), no clock/ticker integration and no
  extra spawn on seek. Reject out-of-timeline lifespan, malformed values,
  and over-budget population (peak counts simultaneous bursts, overlapping
  births and expiration boundary).
- `fillCueFrame(plan, frame, exactFloat32Buffer)`: binary searches sorted
  births for current active cohort, writes packed rows
  [id,x,y,z,opacity,scale,ageFrames] into reused caller buffer, zeros full stale
  tail for exact seek equivalence. Position uses declared analytic constant
  acceleration (illustrative only). Return active count. Immutable source
  plan, no incremental physics, hidden time, frame-order dependence, global
  random, new mesh allocation, or external code. SharedArrayBuffer, proxy,
  subclass and wrong-size arrays rejected; fixed typed-array intrinsics so
  instance accessors are not invoked.
- Integrate only in a separate future review: precompile from an accepted
  director cue's absolute start/end frames (timeline-placement-lab), render
  active rows using the existing Three instancing path, and visually review
  occlusion/safe zones. Preserve current rendering/runtime/QA.

## Actual tests and proposed benchmark

`node --test particle.test.mjs`: seven synthetic tests PASS. Exact onset
frame15, lifetime/expiration/tail, absolute position and fade, repeat/reverse
seek byte-equivalent, seed changes, peak-live bound, reject malformed/proxy/
accessor/shared buffer input. No actual image or browser render.

For a future approved representative flow cue, compare two otherwise
identical 60-frame 1080×1920 CPU render fixtures using the current primary
Three/Givemotion renderer. A updates all preallocated particle positions;
B uses active interval buffer and writes only active instance transforms,
with identical birth data, material, size, count, alpha/depth and camera.
Use bounded 128/512/2048 total counts and identical active cap. Check exact
active IDs/trajectories and decoded frame hash if compositing equivalent;
if not exact, inspect actual image differences, safe zones and labels (no
quality regression). Measure cold setup separately from repeated 60-frame
render wall-time, p50/p95 frame time and available peak RSS on the same CPU
configuration. Repeat alternating A/B. Do not infer render gain from these
pure data tests, and do not add Pixi/tsParticles runtime unless it beats the
existing pipeline on comparable output and passes independent dependency,
security, license and QA qualification. No automatic production use.

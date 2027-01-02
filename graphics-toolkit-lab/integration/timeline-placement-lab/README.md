# Relative placement adapter for existing deterministic timing core

Original MIT lab, not a GSAP runtime/clone. The already reviewed official
GSAP-skills (MIT documentation) informed explicit timeline placement,
labelled sections and batched stagger. The source/reference repository is
separately pinned and inert, not automatically loaded as agent instructions.
GSAP runtime remains HOLD under the distinct non-MIT/no-charge license.

Current core/src/timing.mjs already has absolute time/easing/math and
keyframe evaluation; scene-contract/storyboard already define shot-level
frames. This adapter fills the narrower gap between a motion director's
relative intent and immutable property schedules. It reuses existing
progress/mix/easing functions, adds no second runtime, scene planner,
composition solver, frame loop, or clock.

## Schema

`compileTimeline({totalFrames,entries})` compiles at most 160 plain-data
ordered entries and 2048 actual property writes; total 1..1800 frames.
Each entry has unique opaque ID, no pathname, arbitrary callback or code.

- label: `{kind:'label',id:'HOOK',at:{kind:'frame',frame:0}}`.
- relative placement: `{kind:'label',ref:'HOOK',offsetFrames:0}`,
  or `kind:'after'/'with'` references an earlier clip's last stagger end
  or first start respectively. All labels/references must already be
  declared. Forward/unknown/circular placement is rejected instead of
  silently resolving later. Offsets may be negative only if resulting
  placement remains in range.
- clip: `{kind:'clip',id:'reveal',targets:['hero'],property:'x',
  at:{kind:'frame',frame:15},durationFrames:30,staggerFrames:0,
  from:0,to:120,ease:'smooth'}`. Targets distinct; stagger offsets are
  integer index times staggerFrames. Group end includes the final target.
  Each clip writes exactly one named property on each named target. Same
  target/different property or different target/same property can overlap;
  simultaneous same-target/same-property writes fail. Adjacent ranges
  share a boundary but are half-open; gaps hold the previous endpoint.
  A following clip's explicit from must equal the prior to, or reject
  an undeclared discontinuity. No blending/reset policy is invented.

`seekFrame(compiled,frame)` returns frozen actual target/property values
and active clip identity. Before first interval hold its explicit initial
value; at/after end hold exact to. Valid frame indices 0..totalFrames-1;
time is never inferred from history, wall clock or global ticker. Only
module-produced immutable compiled values are seekable. Plain data records,
dense arrays, closed fields and finite scalars only; proxies/accessors and
unsafe identifiers fail without invoking user-supplied property getters.
No path execution, external code, network, render, publishing or activation.

## Actual original synthetic tests

Run `node --test placement.test.mjs`. Seven tests prove:

- label HOOK frame0, hook owns *exactly frames 0..14*, reveal starts frame15;
  stagger on three distinct targets starts 18/22/26 and group ends36.
- accidental second write to same card/scale over frame24 rejects;
  independent rotation succeeds.
- half-open adjacent continuity and hidden-reset rejection.
- unknown/forward/circular reference, invalid times and duplicate identifiers.
- complete deterministic values over 90 frames vs reversed and repeated
  arbitrary seeks, frozen results and rejection of forged compiled data.
- malformed/proxy/accessor inputs rejected without property evaluation.

No visual rendering or measured speed improvement claimed. Future adoption:
compile action schedules once at director preflight, map them to existing
absolute scene frame seek, compare pixel/state hashes under shuffled seek, and
check actual frame-time/layout measurements in an isolated fixture before
promoting; current scene/continuity/caption/audio/title/publishing gates
remain unchanged. No automatic production registration.

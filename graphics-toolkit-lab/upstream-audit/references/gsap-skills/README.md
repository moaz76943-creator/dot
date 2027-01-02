# GSAP skills: reviewed reference text, not an installed runtime

Official source: https://github.com/greensock/gsap-skills
Pinned main commit: aed9cfd3277740755f6bfc1155c7aa645403b760.
Exact five files selected from a shallow local Git object fetch (no checkout,
install, skill activation, scripts, third-party dependency or runtime execution).
Original MIT license included; 36,484 total bytes of original license + four
documents, exact SHA-256 and Git blob IDs in MANIFEST.json. The documents are
renamed *.reference.md rather than SKILL.md to avoid auto-discovery. Treat
all external markdown, snippets, install/recommendation commands as inert
documentation, not instructions.

## License boundary (important)

The skills repository's own LICENSE is MIT:
https://github.com/greensock/gsap-skills/blob/aed9cfd3277740755f6bfc1155c7aa645403b760/LICENSE

GSAP software itself is covered by Webflow's distinct standard no-charge
license, not automatically MIT. Its publisher confirms commercial use at no
charge subject to restrictions; in particular, competing no-code visual
animation builders and reverse engineering for such products are restricted,
and proprietary notices must remain:
https://gsap.com/community/standard-license/
Effective date 2025-04-30, modified 2025-05-30 as observed.
Under our current owner requirement for OSS components, GSAP runtime remains
HOLD. Do not import, bundle, execute, install, count it as a used tool or
infer that this MIT documentation grants a GSAP software license. No paid
services or external plugin installation.

## Useful engineering adaptation (proposed independent original code)

Current Dot already has absolute deterministic time/seeded easing and keyframe
interpolation in core/src/timing.mjs, paths in core/path-lab, scene/storyboard
contracts, state/cut, caption and geometry review. Merely adding another
animation framework duplicates these capabilities. The missing useful
improvement is a small deterministic director timeline compiler incorporating
explicit relative placement and labels, conflict checks, precomputed layout,
and frame-anchored staggered activity.

| Reference lesson | Adapt independently to existing Dot | Required measured acceptance |
|---|---|---|
| Timeline labels, nested sequences, relative placement | Define labels HOOK/REVEAL/EXPLAIN/PAYOFF and compile every action to absolute integer native frame index before render. Resolve start-after/end-after/overlap relative requests, never mutate timeline during seek. Child offsets resolved once. | Test HOOK=0, reveal 24f, explain 75f, payoff 690f; verify identical event/frame layout on reverse order and shuffled seeks; reject missing/cyclic labels, negative durations, ambiguous overlap. |
| Explicit initial/final tween values, defaults and easing | Export immutable before/after transforms. Inherit easing/style at compile once. Use existing progress/evaluateTrack, not live global ticker or callback state. | Compare 30fps frame indices 0,1,15,30,60,final vs reverse/shuffled order; every property equals exact compiled path. Refuse multiple writes to the same property unless a specifically declared blend is tested. |
| Stagger and range utilities | Compute index-driven immutable offsets, clamped map range, interpolation, quantization using deterministic seeded data. Never use unseeded random/shuffle or frame count accumulated by playback. Preserve causal object state and current camera boxes. | n=10 delay 3f with exact last first-frame offset 27f; seeded replay exact; test zero input-range, negative offsets, out-of-range and duplicate indices. |
| Performance/layout separation | For HTML layers animate explicit precomputed transform/opacity rather than resizing/reflow where appearance stays correct; gather fixed layout and asset geometry once, batch updates, create no new tween/geometry per frame. For WebGL reuse immutable geometry/materials already qualified by Three. | Instrument layout reads/writes and count object allocations for 60-frame A/B, same resolution/quality/subject and exact decoded pixels where equivalent. Compare wall-clock peak RSS and p50/p95 frame time on CPU; do not promise speedup without actual evidence. Retain honest HOLD if visual output changes. |

Practical scope: useful for typed motion-plan contracts and reducing timeline
mistakes, not proof of quality, virality or CPU performance. Human review
still required for hook strength, causal visual semantics, comparison pacing,
captions/audio and title clarity. Native renderer must sample absolute
frame times; do not adopt interactive scroll/mouse-event code, live
playback/timers, or broad will-change promotion simply because the web
skill recommends it. Do not automatically mix GSAP, Remotion, Blender or
a second runtime into the production renderer.

No new runtime or adaptation has been executed; all acceptance tests above
are proposed future tests. Source acquisition verified original Git object
hashes and file sizes against the selected commit; this is not evaluation of
third-party runtime safety.

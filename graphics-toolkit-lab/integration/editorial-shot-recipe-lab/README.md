# Editorial shot recipes — reference audit and original match-cut planner

## Source verification (2027-01-02, read-only)

Official public repository: [Video Shotcraft](https://github.com/Vincentwei1021/video-shotcraft).
Read-only `git ls-remote` confirmed main revision
`7c8f06b6720833a48809f2201d8085b78fa4a486`.
At that exact revision, [README](https://github.com/Vincentwei1021/video-shotcraft/blob/7c8f06b6720833a48809f2201d8085b78fa4a486/README.md#shot-library)
documents 124 cards, 150 shot previews, 10 functional classes and editable
product promo templates; [LICENSE](https://github.com/Vincentwei1021/video-shotcraft/blob/7c8f06b6720833a48809f2201d8085b78fa4a486/LICENSE)
is Apache-2.0. README's separate asset terms distinguish code/docs, sound files,
background tracks and Remotion licensing. The official gallery link and
[Aesthetic rules document](https://github.com/Vincentwei1021/video-shotcraft/blob/7c8f06b6720833a48809f2201d8085b78fa4a486/references/aesthetic-rules.md)
were discovered at the pinned reference. The exact individual camera-card
file was not accessible through the documentation lookup; no card implementation
or audiovisual demonstration was downloaded, viewed, or copied. Counts are
publisher documentation, not independently enumerated or performance-tested.

Do not execute/install this skill, its demos, renderer, workbench, publishing
integration, sponsors' paid services or other external instructions. Remotion is
outside the owner-approved runtime. Source documentation is not an asset
license: no screenshot, graphic, copyrighted track or sound file imported.
All actual future sounds must be separately verified CC0 physical Foley;
the authorized male narration remains Kokoro am_michael and music remains zero.

## Five transferable methods (original design translation, no code reuse)

1. Camera category / exploded assembly: show an actual internal mechanism
   using isolated procedural parts and a physically intelligible cutaway, then
   return to the intact device. No arbitrary disassembly or fake exploded
   result; the cutaway is an illustration, not measured engineering proof.
2. Transition category: preserve the same recognizable object, state, screen
   anchoring and orientation over a deliberate match cut. Use a close-up to
   reveal new information, not merely repeat imagery with a new zoom.
3. Light/emphasis category: one controlled light response that reveals
   real local surface structure (seal, material edge, moving component).
   A decorative spotlight alone cannot count as a causal hook.
4. Interaction and data categories: demonstrate a physical before/action/after
   comparison using the same object under declared conditions, analogous to a
   legible state reveal rather than UI decorations, diagrams or graphs.
5. Rhythm and editable-track concept: schedule cuts around observed speech
   and local events; retain separate visual/audio/caption assets and exact
   reusable ranges. No musical beat analysis or freeze-filling with arbitrary
   camera movement. Existing segment/audio identity gates remain authoritative.

All are adaptable using local deterministic HTML/Three.js, the existing
camera/composition helpers, absolute frame timing, and FFmpeg. This note does
not claim Shotcraft's runtime performance or production success.

## Original reusable recipe: contrast → cause → reveal → replay → use

One subject with a distinct physical problem and outcome. Working example is a
synthetic pad with a visible compression and restoring action, not a specific
real topic, product, film or licensed asset. Use this recipe only when
applicable: it is not a universal style requirement.

- Contrast hook: physical subject action starts by native frame 15; meaningful
  visible event by frame 60. Camera held enough to see the action; 0–2s.
- Cause detail: cut closer to the same physical state at the subject's
  projected anchor, then reveal a specific component/action; roughly 2–6s.
- Mechanism reveal: one distinct interior/local physical transformation
  (e.g. cutaway or actual pressure/contact), roughly 6–12s.
- Result replay: controlled full object view reveals consequence, roughly
  12–18s, with dynamic action rather than a static hold.
- Practical context: match the same resulting subject state into a useful
  real-life context and show a concrete benefit/next action, roughly 18–28s.

Beat ranges are authoring suggestions; the actual native boundaries should
come from the existing observed-audio timing and storyboard pipeline, not a
new scheduler. Use distinct shots only when they communicate new evidence.
No people, hands, animals, sharp or dangerous objects, baked-in text or music.

### Plan-level reusable check

`recipe.py` checks a narrow five-beat recipe with 1–3 ordered subshots per beat and an explicit native 30fps,
24–35 second contiguous timeline, opaque short identifiers, declared subject
state transitions, and hook timing. Each beat needs at least one declared action.
A subshot may explicitly declare no action (both event fields null and state
unchanged); it never counts as physical motion. Intra-beat action gaps,
freeze and actual visual meaning are deferred to the actual hook-motion gate;
this planner does not force one long shot per beat. At least two edges use the planned
matched subject state including result→practical context. A match requires
the same subject and state plus projected anchor displacement ≤54px,
scale ratio .80–1.25 and wrapped axis difference ≤20°; these are original
conservative design tolerances, not validated audience metrics. Other edges
are explicit deliberate cutaways. Native horizontal anchor bounds x80–1000
and y100–1220 leave lower caption room; the projected width must fit
horizontal bounds. Anchor height, physical truth, projected pixel identity,
occlusion and visual legibility still require actual camera geometry and
independent rendered evidence.

The data-only helper has no file I/O, external dependencies, dispatch or
registration. It expects trusted planner records and is not a sandbox for
untrusted executable Python objects. A declaration does not authenticate an
actual scene or reviewer; pass is recipe coverage only. The storyboard,
hook-motion, native glyph and release gates remain separate. The inert
[visual critique adaptation](IMPECCABLE-REVIEW.md) supplies human review prompts,
not extra duplicate automatic caption/contrast gates. A failed
match cut can be redesigned or replaced with a specifically motivated
cutaway, not silently stretched or disguised.

Run locally in this directory: `python -B -m unittest -v test_recipe`.
Twelve synthetic checks passed: the original eight (bounded match, wrong
state/subject, unsafe anchor, scale/position/axis mismatch, late hook, frame
gap/edge, no declared state change/invalid integer, angle wrap), plus valid
8/10/12 subshots, missing/out-of-order beat, >3 subshots/missing beat action,
partial event/unexplained state change. No actual frame generation,
render speed, source asset access or publication. No external code copied.

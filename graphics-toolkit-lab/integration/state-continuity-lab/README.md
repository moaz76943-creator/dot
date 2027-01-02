# State continuity at cut — isolated evidence lab (no render)

Purpose: catch a physically implausible jump at an edit even where pixel/SSIM checks pass. A new shot may legitimately change scale or camera framing; compare a measured **normalized reference**, not raw pixels. This module consumes typed, bounded, independently observed state/geometry inputs. It does not itself see media, infer semantics or authenticate observations.

## Input and decisions

`auditCut({before,after,intent})` returns PASS, FAIL or HOLD with reason codes and geometry intervals. Only plain data records and dense arrays accepted; NaN, infinity, accessors, proxies, sparse arrays, symbol keys, duplicate anchor IDs and unsupported fields fail closed. Node built-in proxy detection prevents accessor/trap execution during validation.

Snapshot:
- `subject`: same stable subject ID on both sides; separate identity gate is required if subject changes.
- `evidence`: `observed` or `unknown`; unknown snapshot is HOLD.
- `states`: bounded string IDs, e.g. `{body:'compact', lid:'open'}`; all state keys must exist on both sides. Labels alone cannot override geometry.
- `basis`: `{id:'reference_width',kind:'calibrated_projection',referencePx:400,uncertaintyPx:0,uniform:true}`. Supported kinds calibrated_projection/visible_reference. Camera scales can differ, but basis ID and basis kind must match and refer to the same physical reference, and projection must be uniform. Different kinds are not presumed equivalent even with identical IDs; provide independently established equivalent evidence in a common kind before rechecking. Missing/noncomparable basis HOLD.
- `anchors`: observed complete feature length or aspect, with explicit uncertainty in pixels. E.g. `{id:'layer',kind:'length',axis:'y',px:40,uncertaintyPx:1,complete:true,evidence:'observed'}`. Aspect uses `widthPx`, `heightPx` and uncertaintyPx instead of length/axis; incomplete cropped silhouettes HOLD.

Intent:
- `{kind:'same_state'}`: no state or undeclared geometric mismatch. Camera change alone is allowed through a comparable normalization.
- `motivated_time_jump`: observed `time_marker` or `before_after_pair` cue, with any changed state declared exactly as `changes:[{key,from,to}]`. Cue is not permission to waive arbitrary geometry.
- `explicit_changed_state`: observed `causal_action` or `before_after_pair` cue, exact declared changes, and bounded geometry transitions for changing anchors e.g. `anchorChanges:[{id:'layer',direction:'increase',minRelative:.25,maxRelative:.6}]`. Undeclared anchors continue under same-state limits.

Cue shape: `{kind:'causal_action',evidence:'observed',observation:'transition_review'}`. A missing/unobserved or wrong-kind cue is HOLD. A demonstrably undeclared state change, contradictory expected direction, different subject or geometric jump is FAIL. Ambiguous measurement ranges/missing independent anchors are HOLD, not PASS.

## Normalization and limits

Length: observed feature px / physical reference px. Aspect: observed complete projected height/width on uniform projection. The interval propagates numerator and denominator uncertainty. Relative signed difference is `(after-before)/max(before,after)`; interval evaluated at extrema. Same-state provisional limits fixed at 15% relative normalized length, 12% relative aspect. Entire interval within limit PASS; entirely beyond limit FAIL; straddling boundary HOLD. These are explicit **lab starting thresholds**, not universal physical tolerances. Directional changes are bounded .02–.90 and require a declared semantic state transition, not a blanket waiver.

Assumptions: sufficient sample quality, genuinely comparable feature identity, meaningful calibration and a reviewer-supplied observation. Pixels/typed labels cannot establish semantic truth, physical measurement, intent, provenance or creative quality. Never substitute this module for actual frame review, a release gate, exposure/crop/occlusion checks, physics or provenance validation.

## Run and integrate

`node --test state-continuity.test.mjs`

Use after native decoded boundary checks in addition to temporal motion/blank/SSIM checks. Produce a per-cut receipt with independently reviewed visual correspondence and evidence intervals. Do not advance release if required cut FAIL/HOLD. Do not auto-correct material just to clear the numeric limit. Keep camera-only motion distinct from actual local change. This remains an isolated lab pending integration review; it does not enable render or publishing.

Public payload is ONLY the allowlist in PUBLIC-FILES.json and that manifest itself. The private-local/ subdirectory is excluded, not included in public transfer/commit; no private media, observations, paths, hashes or provenance may be added to the public package.

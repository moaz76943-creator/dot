# Optional matched-state transition evidence advisory

Original bounded NumPy diagnostic for two explicitly aligned before/after visual states at a planned cut. This answers where declared pixels change between selected states, not motion during a shot (spatial-motion advisory), image identity, semantic meaning, color/readability quality, actual optical registration, physically plausible deformation or creative approval.

## Input contract

Use `inspect(before, after, native_size=[width,height], target_rois=[...], control_rois=[...], intent="orientation_change", verified_source_alignment=True, verified_independent_intent=True)` only with already decoded actual uint8 RGB arrays at exactly the same verified native 9:16 raster (max 1080×1920 equivalent pixel count). Same camera, surface, scale and color management must be verified independently by the caller before analysis. The attestation is not a proof of provenance. No auto alignment, resampling, warping, mask inference, file reads or image modifications.

Target ROIs (1–4) contain declared expected changed element, e.g. an object's orientation or a part state. Control ROIs (2–4) are separately declared, textured, fixed regions expected to stay unchanged. Rectangles use integer native pixel-edge [x0,y0,x1,y1] coordinates, all pairwise disjoint, in frame and at least 64 pixels. Declare regions and semantic intent independently before inspecting results; no selecting convenient controls to force favorable output. Intent is a descriptive choice from orientation_change, position_change, part_state_change or material_appearance_change; the module does not prove that such change occurred, that two photos show the same object, or that a transition represents real physical motion.

## Diagnostic outputs

- Per region and aggregate: mean absolute RGB-channel difference (MAD), changed pixel count and fraction using a fixed advisory max-channel difference threshold 8 code values, declared ROI coverage of frame and changed coverage of frame. These refer only to declared pixels, not full scene motion or a subject silhouette.
- Target-to-control **change contrast ratios**, one for MAD and one for changed-support fraction. This is ratio of observed change magnitudes, not WCAG color contrast. Zero control denominator yields null—not infinity, automatic advantage or any inferred alignment.
- Each control's simple mean-RGB intensity spread (90th–10th percentile) and mean neighbor absolute difference are rough texture indicators, not photometric luminance. Weak texture (spread <12 or neighbor mean <2), or any control change MAD >2 or changed support >2%, returns HOLD. These fixed synthetic values are not calibrated camera/light/codec tolerance or quality gates. Strong local controls may still miss a global or local misalignment elsewhere; no guarantee.
- If controls are supported, report no target change at diagnostic threshold, low target change (MAD <2 or support <2%), or localized target change observed advisory only. This is a spatial comparison of two states, not evidence that a morph, simulated physics, interpolation, object persistence or actual motion happened between them.

No threshold adjustment or edit performed. Every output retains production_ready, semantic_approval, overrides_actual_gate, physical_process_proven, object_identity_proven and edit_performed false. Do not retouch or crop solely to inflate measured difference. Actual visual/semantic/pixel QA, material consistency, captions and playback must be reviewed independently.

## Synthetic tests

Run `python -B -m unittest -v test_matched_state.py` in an existing trusted NumPy environment. Nineteen invented fixtures cover stable scene/no change, local target changes and small support, changed/global shifted controls, weak texture, ratio null with zero observed control change, coverage, missing inputs/attestations/intent, invalid/overlapping ROIs and shape/dtype, and immutable originals. No actual video, source image, file path, private measurement, media decoder, native rendered frame or actual production receipt distributed. Synthetic tests are not evidence for a delivered reel.

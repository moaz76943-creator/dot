# Optional portrait composition geometry advisory

Original bounded standard-library diagnostic of declared subject and essential feature rectangles at explicit sampled video frames. This is not image analysis, recognition, saliency, occlusion detection, object tracking, actual visibility, a renderer or an automatic cropper. It complements pixel feature visibility (contrast/detail) and spatial-motion coverage (changed region), without substituting for them.

## Contract

Call `inspect(records, safe_zone=[x0,y0,x1,y1])`. Use normalized integer pixel-edge coordinates on each portrait axis, from 0 to 10000; x and y are independently normalized, so this is not a physical-pixel aspect calculation. Declared boxes may extend outside the frame within bounded coordinates to identify clipping; safe zone must be inside frame. The caller verifies box provenance and chooses a conservative subject-safe region independently. No automatic box inference or assumption that empty area without declared boxes is truly empty.

Each of up to 60 strictly increasing sampled frames supplies:
- `frame` absolute integer frame index, `subjects` list of bounded unique region IDs, roles hero/context and positive rectangles. `layout` single_hero or multi_hero_comparison with corresponding count. Context objects do not inflate hero occupancy.
- `features` list of essential feature boxes and parent subject IDs, entirely inside the declared parent rectangle. Distinct region IDs, no implicit feature inference. `focal_id` names the explicit hero or essential feature for narrative attention, or null to report missing focal declaration. A supplied focal ID proves neither visual salience nor meaningful action.
- `negative_space` none, caption_space, comparison_context or planned_reveal. Explicit intentional negative space changes the headroom advisory wording; it does not hide small, clipped or unsafe features.

The module measures exact integer axis-aligned visible rectangle union areas (overlap not double counted), per-hero/feature clipping, hero safe-zone occupancy, first declared content top and focal box fraction. Advisory flags use uncalibrated geometry heuristics: aggregate hero union under 16% of frame, individual hero under 4%, essential feature under 0.5% or normalized short axis under 4%, no content/hero in top 27%; clipped heroes/features, essential/focal outside safe zone, missing focal declaration. These are review prompts, not quality thresholds, not automatic crop, not low-resolution pixel evidence. Large empty regions can be intentional; hero size in an opening establishing shot can legitimately be smaller. A null focal declaration remains unknown, and comparison heroes remain independently visible in the report.

All output is explicitly `DECLARED_PORTRAIT_GEOMETRY_ADVISORY_ONLY` with visible contrast/identity unknown, production_ready/semantic_approval/overrides_actual_gate/crop_or_edit_performed false. No automatic pass even when no warnings. Boxes can be inaccurate, cover transparent/occluded/background area, or miss the true subject; union area is a geometric upper estimate, not measured object silhouette. Samples cannot establish intermediate behavior. Validate actual frames, contrast, motion, visual identity, caption collisions and context separately.

## Synthetic tests

Run `python -B -m unittest -v test_portrait_composition.py`. Sixteen purely invented rectangle fixtures exercise large hero, undersized hero/essential feature, overlapping boxes exact union, context separation, intentional headroom, clipping, safe zone, missing/invalid focal, feature containment, invalid records and clocks, input immutability. No actual footage, image paths, measurements or prior receipts distributed. No external dependencies or I/O.

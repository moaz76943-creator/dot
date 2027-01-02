# Subject-motion diagnostic — HOLD, not release gate

This small original lab separates declared background/camera motion from residual changes inside a declared hero screen region. Uses existing NumPy 2.3.5 + FFmpeg, no CV2, model, package install, or rendering. Bounded existing clips <=150 native 30fps frames, decoded 180×320 grayscale. A plan explicitly declares nonoverlapping normalized hero/background rectangles and native frame pairs (max12 frame separation). Fit uniform scale and x/y shift on selected textured background pixels only, using deterministic coarse/fine search on 3×3-smoothed luminance and 85%-trimmed MAE. Reject insufficient texture (<50 sample points), excessive background fit residual, overlap below threshold, or failure to improve actual unsmoothed background ROI by at least5% when raw background MAE>2. This model cannot estimate arbitrary rotation, shear, perspective, object identity, occlusion or parallax. Cuts must be explicitly excluded; UNKNOWN never passes. Raw and aligned hero MAE, background MAE and excess residual all recorded. The provisional statuses are diagnostic proxies only, thresholds set against synthetic controls, not universal perceptual rules.

## Tests and negative/positive proof

PYTHONDONTWRITEBYTECODE=1 python -m unittest -v test_subject_motion.py, 6/6 actual PASS. Original seeded synthetic examples only, not stock. Pan-only: fitted dx4 dy−3, raw hero MAE58.2635, aligned0, background0. Zoom+pan: fitted scale1.03 dx2 dy−2, residual hero20.7951, background20.1467, excess0.6484; classified camera-only/low-local-change, not claimed zero error because resampling texture introduces interpolation differences. Moving object + same pan: residual hero27.2881, background0, local residual detected. Frozen actual synthetic: zero. Flat background UNKNOWN; overlapping ROIs rejected.

## Actual approved-reference comparison (not a new reel)

Two existing 75-frame 2.5s 540×960 silent clips: baseline downscaled from actual decoded approved-study oven raw frames0..74 (SHA256 in actual-plan.json), candidate full-sized anchor push and sequential open/closed match-cut (SHA256 in actual-plan.json). Videos and frame images intentionally NOT included; the portable input paths are placeholders, substitute authorized same-hash local files. Receipt pins exact byte identities and native timestamps. Shared first-view frames0..34 paired identically; later shot layouts evaluated internally, no cross-cut pairing.

Actual results after fit-quality rejection:
- Baseline 5/6 common pairs local residual (door movement), 1 UNKNOWN because unsmoothed background fit not improved. All6 split comparison pairs UNKNOWN (near-flat declared background), so no claim of absent motion there.
- Candidate4/6 common pairs local residual, 2 UNKNOWN because poor background fit. Later 6/6 candidate internal pairs low hero change, actual raw hero MAE .2022,.3032,.2736,.0097,.0013,0.0. This matches independent original FFmpeg freeze inspection (1.1667–1.7, 1.9 onward).
- Representative actual aligned frame pairs (6→12 baseline and candidate; 42→48 candidate) manually viewed in temporary montage, not shared in lab. First two clearly show door shape changes after a small fit, with background broadly stable. Final pair shows almost identical cavity and mostly black residual. Do not infer meaning from residual brightness.
- Manual simultaneous open-versus-closed comparison constraint is PRESENT in baseline and MISSING in candidate, recorded separately as HOLD; the algorithm does not identify comparison semantics.

## Run
Prepare an authorized local copy of each exact-byte input and update only paths in actual-plan.json copy. Run python subject_motion.py --plan <plan.json> --out <receipt.json>. Source/receipt hashes in SHA256SUMS; no production changes, no upload, no release. Do not include any video or extracted frames in a public tool bundle.

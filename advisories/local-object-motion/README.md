# Local object motion advisory

Diagnostic for one independently verified, continuous shot sampled from actual
native frames; NOT a semantic detector or release gate. Original bounded NumPy
implementation, tested locally with NumPy 2.3.5. OpenCV was not available in
the current Python environment; no installation was attempted. No browser,
media reader, renderer, optical-flow module, or external code. Caller must
provide native-frame or explicitly documented consistent-resolution uint8
grayscale/RGB arrays, ordered exact integer-millisecond sample timestamps,
a manually declared hero region, disjoint static background reference region,
and declared caption exclusions. Source and same-shot attestation mandatory;
the function cannot prove either. 4–256 samples, 50–250ms cadence, bounded
image sizes and region coordinates. No temporal interpolation or retiming.

## Method
- Find distinct textured patch locations, reject low texture and ambiguous
  matches, track using bounded normalized correlation forward and backward.
- Fit deterministic robust **partial affine similarity** (translation,
  rotation, uniform scale) to spatially distributed background matches;
  reject unsupported estimates. This is not a full six-parameter affine,
  homography, compensation for parallax, or camera solve.
- Independently track hero patches, subtract camera-predicted geometric motion,
  and report residual displacement and moving-track fraction per adjacent
  interval. Pure camera pan, brightness change and declared overlays cannot
  earn motion credit from global optical flow or luminance change alone.
  Excluded captions never supply tracks; unknown overlays can confound results.
- Diagnostic-only initial values: >=35% supported hero tracks have residual
  >= max(2 px, 1.4% of shorter image dimension, 3× median background residual);
  active sampled intervals must cover >=60% of sampled elapsed time and longest
  inactive sampled gap <=350ms. These are synthetic design values, not calibrated
  production thresholds. Insufficient or ambiguous tracking immediately HOLD;
  no credit for unverifiable cuts. Only a single independently verified shot
  per call: across-shot transitions, cuts and unknown shot boundaries must not
  be counted as continuous local motion.
- Returns HOLD or ADVISORY_LOCAL_TRACK_MOTION, production_approval always false.
  Even positive tracks do not identify a person/object, physics, meaningful
  action, continuity between samples, or creative quality. Inspect the actual
  media independently. Camera parallax, reflection, overlay or image warp can
  appear as local residuals, and subtle/textureless/liquid motion may be missed.
  Large/fast motion beyond search range, strong rotation/zoom or occlusion may
  fail tracking (honest HOLD). No whole-frame processing claims.

## Synthetic evidence
17 tests on small invented 128×128 arrays:
- Static and pure pan: HOLD, active share 0.0 and longest inactive sampled gap
  450ms. Pure nearest-neighbor zoom: HOLD due insufficient tracking, not
  successful zoom compensation. Translation and translation+pan each produce
  advisory local track motion, active share 1.0, sampled gap 0ms.
- Aliased nearest-neighbor rotating texture: first interval detected active,
  later insufficient tracking => HOLD. Do not claim rotation reliability.
- Global illumination, cuts, caption-only changes (including inside hero when
  excluded), partial occlusion, low texture, long inactive gaps, malformed
  clocks/format/ROI and missing attestation all remain HOLD.
Run: OPENBLAS_NUM_THREADS=1 python -B -m unittest -q
Actual local run: 17 tests, 1.026s in this small synthetic fixture suite.
No real clip measurements, semantic validation, OpenCV parity, renderer speed,
or production quality benchmark. Before any integration, test separately
approved real clips with independently frozen hero/background/caption ROIs,
exact source frame/time receipts and blinded human motion annotations; calibrate
false positives/negatives on diverse real cases and keep existing gates intact.
Do not force an automatic motion PASS or use this to fill today's production.

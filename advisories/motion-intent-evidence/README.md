# Motion-intent evidence advisory

Original standard-library checker for a future explicitly planned rendered
scene. No renderer, media read, mask generation, motion inference, automatic
repairs, external tools, universal optical-flow claim, or release approval.
Result is HOLD or ADVISORY_INTENT_PIXEL_CONSISTENT; production_approval always
false and independent semantic review always required.

## Receipt contract
The invented test fixture documents the strict input schema. Freeze independent
plan SHA before rendering and provide exact native source, projection/camera,
pixel and frame-clock receipt SHA, with attestations of external verification
and same-shot continuity. All sample frames are within a declared inclusive
shot range, ordered exact CFR frame/PTS with rational timebase and origin.
First/last samples cover shot endpoints; cadence <=0.2s; 4–256 bounded samples.
Cuts, hidden shot boundaries, sparse evidence, or unverifiable timing HOLD. This
cannot prove continuity between samples; inspect the actual media.

Each sample declares independently verified camera, entity and stationary
reference pose (6 bounded integer coordinates using a separately documented
fixed convention; this checker does not solve projection). Declare the actual
projected tracked feature and reference centers plus counterfactual projection
of the immediately previous entity pose under the current camera. The latter
is necessary to avoid counting a camera pan, zoom, dolly or orbit as object
motion. If the camera is identical, counterfactual and reference projection
must remain consistent; unchanged entity pose must yield same counterfactual
and actual projection. Stationary reference pose cannot move.

Independent actual pixel witnesses (visible mask centroid or genuinely tracked
feature ROI centroid, same native coordinate convention as projection) bind
each exact decoded frame SHA and independently obtained witness mask SHA to
actual visible centroid/area, verified visibility and source. The entity and
reference witnesses must be disjoint, must exclude title/captions/wipe-only
motion, and must be visibly supported; projected intent alone is rejected.
The supplied mask SHA must refer to the exact independently verified
frame-specific witness, not a reconstructed or nominal geometric mask. Pixel
counts and centroids cannot be checked without source media and masks; caller
must independently verify them. All spatial coordinates are integer millionths
of frame axes; actual frame size declares area bounds. For simplicity
partial/occluded support below half declared projected feature area HOLD;
tiny or unknown witness HOLD. This is a synthetic design bound, not calibrated
semantic visibility. A rotating object whose centroid does not move may need a
predeclared off-center visible feature; never change witness after reviewing.

## Computation and limitations
Actual centroid displacement minus camera-only counterfactual displacement
is compared to expected projected local displacement. A separate stationary
reference witness checks projected camera displacement and provides an observed
reference residual; subtract that discrepancy as a further relative-motion
cross-check. Require changing entity pose, local projected and observed
motion above illustrative 2.5% normalized distance and agreeing direction,
both model-compensated and reference-relative. Projection/witness match
tolerance 0.8% normalized, pair comparison tolerance 1.6%; these are synthetic
diagnostic values only, not production thresholds. Active sampled intervals
must cover >=60% of first-to-last sampled duration, with no inactive sampled gap
>0.35s. Does not include terminal frame display duration or interpolate motion.
Camera-only pose change, stationary entity, caption role, wipe evidence,
insufficient/occluded pixels, wrong projection, inconsistent frame/mask hashes,
missing attestations or invalid clock HOLD. Even a consistent transform and
pixel trail may be a 2D layer warp, fake physics, nonphysical visual effect,
misidentified object, or stale/fabricated testimony. This is not an aesthetic
gate, actual visibility detector, identity proof or real-motion ground truth.

No actual evidence, media or private measurements included. All test fixtures
are entirely invented. No runtime/model installation or actual calibration.
Before using with a rendered scene, independently verify actual frame pixels,
mask/ROI provenance, semantic intended action and camera/actor transforms.
No automatic production routing or threshold override.

Run: python -B -m unittest -q

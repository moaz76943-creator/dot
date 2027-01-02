# Action-window pacing advisory

Original standard-library **additional** layer over already independently
verified motion-intent action-shot receipts (unchanged prior tool). It never
turns an upstream HOLD into a positive result. No media, inference, rendering,
threshold adjustment of prior tools, or production approval. Output HOLD or
ADVISORY_ACTION_PACING_CONSISTENT with semantic review still required.

Before a new render, freeze semantic windows/shot IDs, planned visible entity
translation or rotation of a predeclared visible feature, projected endpoint
delta in normalized integer coordinates, and explicit bounded rest or cut.
The plan SHA and independent actual source/receipt SHA must be externally
verified. The checker cannot prove supplied digest authenticity or whether a
mask really covers a physical object. It accepts only exact unchanged upstream
action-shot advisory consistent receipts (aggregate attestation), and reads
their exact actual decoded relative-motion pairs without recalculating a novel
activity classification. Unknown evidence stays HOLD. No fabricated pairs,
manual recategorization, or replacing the global gate with these windows.

Intervals are contiguous half-open native-frame-edge intervals covering first
through last sampled frame, using exact rational FPS and no interpolation.
This describes elapsed sampled time, not final frame display duration.
ACTION pairs cover each window exactly, cadence <=0.2s, projected local delta
sums equal frozen endpoint delta (may be zero for a legitimate out-and-back;
path must still contain active motion). Active pair must carry nonzero
expected and observed relative displacement with agreeing direction, and
must be copied from the already verified upstream activity classification.
ROTATE_VISIBLE_FEATURE requires actual moved feature witness; unchanged
centroid or transform alone cannot prove rotation. CAMERA_PAN isn't action.

Illustrative additional constraints for **short-reel** action pacing:
each action >=60% active sampled time, max weak run <=0.35s, *terminal*
weak action tail <=0.2s. REST explicitly declared and <=0.2s, CUT explicitly
declared exactly one native-frame interval connecting distinct shot IDs.
Neither earns any active credit, and cut/rest cannot reset global quiet-run
accounting. All windows combined >=60% active, <=0.35s contiguous weakness.
These are proposed synthetic diagnostic values, not calibrated audience
quality or permission to relax existing global motion/freeze requirements.
Scene holds, title changes and camera movement may be legitimate editorial
choices, but if longer than this strict short-action profile the checker
returns HOLD; independent reviewer decides design changes, never changes a
threshold to pass a specific existing reel. Long-video profiles require
separate evidence and are not addressed here.

17 synthetic tests: positive translation, rotation-visible-feature receipt,
short rest and cut; prior HOLD, missing provenance, long weak run and quiet
tail even when global active share high, overlong rest, cut-as-motion,
undeclared shot boundary, sparse/malformed, false activity, wrong expected
endpoint, incomplete coverage, combined quiet action-tail plus rest, and camera
only all HOLD. Tests are invented input receipts, not actual media.
Run: python -B -m unittest -q

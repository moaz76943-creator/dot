# Visual setup repetition advisory

Original standard-library source-ledger diagnostic, not media comparison,
semantic scorer, mandatory gate or recommendation to change an existing reel.
Inputs are already authorized, verified frame-range/source/base-asset/camera/
crop/pose receipts; no file access, asset decoding, image generation, repair,
threshold tuning or publication. Result ADVISORY_SETUP_LEDGER_ONLY or HOLD;
production_approval always false, independent semantic review required.

## Contract / interpretation
Exact half-open shot ranges must partition the entire declared native frame
count once; rational FPS for dwell seconds. Base is exact dominant source
asset identity (SHA), **not** output clip SHA. A moving object composited over
one base contributes that base's entire shot duration: this is an editorial
setup exposure metric, not fraction of identical pixels. Distinct crops or new
rendered clips do not make the base source new. A scene without one reliably
declared base, multiple unverified layers, or incomplete identity must HOLD
rather than guess.

Camera family is a declared source-verified camera/physical framing identity.
Fixed crop boxes use integer millionths of same base-coordinate axes; unknown
or dynamic crop has null box, no guessed similarity. Compare fixed crops only
on same base and camera family; exact equality and pairwise IoU >=0.90 are
descriptive grouping labels, not creative thresholds. Report exact dwell
share/rational seconds, contiguous same-base runs and all repeated pairs
including nonadjacent returns. Distinct camera families or unknown framing
details are explicit. Source identity/crop/pose attestations are external and
cannot be proven by this code; hashes are data references, not signatures.

Subject identity plus exact declared start/end state hashes and complete
trajectory hash (canonical comparable convention from actual guarded source
state, not fabricated representative still) are optional. Equal endpoints do
not prove same trajectory; different trajectory does not guarantee distinct
meaningful visual action. Unknown pose stays unknown. No camera fitting or
actual pixel similarity is claimed.

Each shot carries an explicitly declared action ID and semantic relation.
Only independent semantic review attested for both shots permits the
corresponding reviewed continuity/different-action/reprise label; continuity
also requires same explicit continuity group. A different role label alone
does not establish viewer-perceived novelty. Legitimate same-base continuity
can be valuable, e.g. show a mechanism opening and re-seating in the same
view; repetition reports should help humans decide which views are useful.
No requirement to replace a genuinely novel physical action with forced cuts
or unrelated backgrounds just to reduce dwell. No automatic quality score,
threshold failure or virality promise. Review actual media independently.

12 wholly synthetic tests covering dwell/runs, nonadjacent base return, near
vs exact crop, reviewed continuity/different action, merely declared roles,
pose/trajectory repeat, unknown dynamic crop and strict input failures.
Run: python -B -m unittest -q

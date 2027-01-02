# Per-glyph dark outline edge support advisory

Original NumPy-only conservative additional diagnostic, distinct from the
earlier aggregate caption-outline advisory. It does **not** change or replace
any actual fill/background metric or gate, certify legibility, create masks,
render captions, edit images, or approve release. Dark outline can visually
help pale fill on pale background, but exact layer evidence is required. No
actual media, fonts, images, model weights, or private measurements included.

## Required evidence
Matching native-resolution uint8 RGB arrays: independently verified clean
background before caption, actual final pixels, and independently verified
same-original-render-call composite matching the actual stock final exactly.
The latter cannot just be an arbitrary copy claimed as evidence: the caller
must independently reproduce/verify exact same-call compositing against
stock final. Exact comparison is conservative; compressed/converted RGB may
differ and then HOLD. Outside all declared layers require original and final
pixels exactly equal, so additional overlays or codec/color differences can
also HOLD instead of treating them as an outline.

Supply independent effective native uint8 glyph-fill and dark-outline alpha
planes and uint16 glyph-owner IDs with zero only outside each layer. Authentic
per-glyph attribution must be externally verified; libass ASS_Image layer
types alone may not establish glyph identity, and legitimate overlap can
make attribution ambiguous. Overlap between fill/outline layers is allowed,
but overlapping pixels cannot be counted as an **exclusive** outline.
Separate paint-suppression renders, a combined RGBA mask, geometric boxes,
caption style/font settings, or darkest final pixels are insufficient.
Missing masks, owner provenance, exact clean/composite registration,
independent glyph identity, native scale, or full glyph coverage => HOLD.
No synthetic owner or inferred layer generation. Input attestations are
unverified references until checked externally; this module cannot certify
their truth. Image and support size bounded.

## Measurement
- Report actual opaque-ish fill (alpha >=128) against actual clean background
  linearized relative luminance, plus actual exclusive outline (alpha >=128,
  fill <=31) against clean background; minimum, p05, median, and fraction >=4.5.
  Neither can substitute for the existing raw-fill-only advisory.
- Separately, for each actual fill-core glyph trace its four-neighbor directed
  outward edges. Each ray must have two adjacent native pixels with strong
  independently attributed same-glyph exclusive outline alpha. Actual ring
  must be darker than actual fill, and both fill-to-ring and ring-to-clean-bg
  ratios >=4.5 at both pixels. Actual dark background alone or faint alpha
  does not earn credit. Report per-glyph supported edge fraction, fill-core
  pixel count and contrast distributions; expose the minimum glyph support,
  not just a caption-wide average. No tiny/edge-clipped/ambiguous glyph waiver.
- Synthetic diagnostic minimum 12 core pixels, 8 edges, 80% two-pixel edge
  support per glyph. This is **not a calibrated minimum font-stroke width or
  viewer readability criterion**; antialiasing, letter counters, corners,
  punctuation, dense glyph neighbors, genuine dark backgrounds, soft or thin
  outlines can legitimately HOLD even when text looks readable. Never
  recommend changing typography solely to force this diagnostic. It is not a
  gate override; independent semantic/native visual QA remains mandatory.

All results HOLD or DARK_OUTLINE_EDGE_SUPPORT_ADVISORY_ONLY;
production_ready/overrides_actual_gate/threshold_changed/semantic_approval
always false. If exact original glyph evidence unavailable, preserve old
fill-only advisory and report outline UNKNOWN. No authorization to patch
libass, instrument runtime, rebuild media or retry a held clip.

15 entirely invented synthetic tests: bright background, mixed backdrop,
thin/low-alpha/absent dark outline, dark background not counted as actual
stroke contrast, composite mismatch, missing same-call/glyph identity,
orphan owner, registration, weak individual glyph despite good others,
frame edge and alpha-owner conflict, immutability. No actual font-rendered
production proof. Run OPENBLAS_NUM_THREADS=1 python -B -m unittest -q.

# Caption atom to spoken-token evidence ledger

Original zero-dependency Python advisory. Validates an externally supplied JSON
ledger that explicitly maps each *single* authoritative display atom to a
contiguous nonempty range of independently observed spoken tokens. This is
not an ASR, pronunciation dictionary, forced aligner, caption writer or repair.
It never executes tools, consumes media, guesses pronunciations or grants
production approval. All results are HOLD or ADVISORY_LEDGER_CONSISTENT;
production_approval is always false.

## Input contract
See the invented test fixture for the complete schema. Every receipt names the
same exact source SHA, uses distinct receipt SHA and an external verification
attestation. Author ledger binds the authoritative caption contract SHA, and
observed path binds the independent transcript SHA. The caption contract must
really be authoritative, not reconstructed from the proposed expansion; the
transcript must genuinely be independent of that expansion. These are explicit
attestations, not cryptographic verification of external records.

The authoritative ordered atom list preserves a decimal such as 12.5 as one
atom. Its author may explicitly declare twelve, point, five as three spoken
tokens, but this code will never invent that mapping from digits. Ranges use
zero-based, half-open spoken token indices, partition the entire independent
transcript exactly once, and may not overlap, skip, split a display atom,
duplicate, reorder or change a token. Repeated words retain different sequence
indices. Missing/conflicting/stale references or coverage HOLD.

The only spelling equivalence is U+2019 right apostrophe versus U+0027 straight
apostrophe; do not equate left quotes, omit apostrophes, fold case, punctuation,
numbers or normalize different words. Output preserves all source spellings in
separate fields. Whitespace-bearing strings are not accepted as single atoms.

Every observed token must come from a raw supported path with independently
calibrated support; unknown, unsupported, interpolated, assumption-only or
zero-length spans HOLD. Intervals are positive, non-overlapping, bounded,
half-open integer samples on exact verified source clock. Any external resampling
or fractional offset must already be reconciled into verified source samples;
this validator cannot infer a sample mapping. The only derived timing is the
enclosing sample interval of the first-to-last observed token, plus its exact
rational seconds. Internal gaps remain genuine gaps; this does not assert
continuous speech or suitable per-frame captions.

## Limits
The checker does not prove the receipt SHA contents, model accuracy,
pronunciation correctness, or actual speech. Correct syntax is not evidence
of acoustic truth. In particular, if the supposedly authoritative contract
itself was wrongly regenerated, the module cannot discover that; an independent
source contract is required. It never uses this output to override any gate.
Preserve actual media and original caption/ASR evidence outside this module.

Run: python -B -m unittest -q
All tests are wholly invented; no private media, timing measurements, engine
weights, ASR calls or actual production evidence.

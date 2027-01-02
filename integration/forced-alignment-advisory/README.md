# Known-transcript forced-alignment evidence advisory

This original, zero-dependency Python module checks **declared receipts**, not
speech. It performs no ASR, forced alignment, media IO, model download, command,
repair, approval or inference. Inputs are ordinary decoded JSON records; do not
pass executable/object-hook data. The result is HOLD or
ADVISORY_EVIDENCE_CONSISTENT and production_approval is always false.

The fixture schema is illustrated in test_advisory.py. Input must carry exact
source/analysis SHA-256, verified sample-clock mapping, raw supported path,
independently obtained transcript and independently annotated onset/end ranges,
plus calibration receipt. The latter must describe actual held-out positive and
negative fixtures and a declared model score scale/direction; the integer
threshold and per-symbol score must use that same scale (scaled fixed-point
integers allowed if the exact conversion is documented). UNKNOWN, interpolation,
missing raw path, unsupported symbol, negative evidence of omission/insertions/
confusability/noise, malformed clock, zero duration or overlaps all HOLD.
The repeated token and decimal are exact transcript atoms: the externally
declared pronunciation symbols may differ from ordinary spelling.

Analysis samples are mapped rationally into source-sample coordinates, including
verified integer source-sample offset. Any fractional delay, resampling trim,
or nonuniform mapping not representable must HOLD upstream; this simple contract
cannot certify it. Endpoints derived from first/last *raw* supported symbols are
compared to independently annotated source-sample uncertainty intervals with
fixed 180 ms maximum distance from interval. Intervals wider than 180 ms,
overlapping ambiguous neighboring annotations, and non-positive ranges HOLD.
This does not prove word timing within a single point, nor guarantee visual
caption timing or natural audible speech. Silence between supported symbols may
be real; no invented boundary is assigned. Require separate review of actual
speech, token identity, completeness, raw acoustic path and calibration.

Digests/attestations are supplied data, not cryptographic verification of their
referents. Independent evidence must be obtained and verified outside this
module; equal transcript, pristine syntax and a model score alone do not prove
a spoken word. A forced aligner can assign a path even to a missing word. The
negative-evidence classification itself must be independently supported by real
calibration/annotation; the enum cannot certify it. This checker cannot tell if
a caller fabricated the entire receipt. Do not route it as a release gate, and
do not use it to repair or approve any held production audio.

Run: python -B -m unittest -q
Tests use invented samples/words/scores; no audio or weights are included, no
actual PocketSphinx/MFA/Whisper performance measured.

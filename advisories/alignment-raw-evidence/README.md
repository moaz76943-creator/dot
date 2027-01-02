# Raw alignment evidence observer (diagnostic candidate)

This is an opt-in, read-only observation of an existing trusted Python caller, not a
new inference engine or an audio/caption gate. No dependency install, network, library
edit, monkeypatch, invocation of inference, waveform write, or automatic timing repair.
The observer uses current-thread CPython profiling around the caller's own operation.
It matches exact supplied Python code objects and model object, not filenames or
function-name strings. The adapter targets the audited faster-whisper
`find_alignment` return-time locals and its `add_word_timestamps` caller. If those
locals or returned rows differ, the diagnostic fails closed. No runtime is bundled.
The caller must independently verify installed code, model and decoded input pins,
including the imported native alignment library, before any authorized inference.

The result contains recognized token IDs, raw text/time index pairs, lexical
probabilities, exact integer model-grid samples, and observed official preprocessing
seconds. Grid boundaries are checked against the official pre-processing return;
they are model indices, **not** measured acoustic onsets. Probabilities are lexical
scores, not timing confidence. Exact post-processing comparison uses unchanged word
sequence, including punctuation and whitespace. If punctuation merges or atom counts
differ, comparison is HOLD, no heuristic text pairing. A caller with an independently
validated atom mapping may implement a separate review, not alter this result.
No rounded sample boundaries or synthetic positive durations are generated.

The diagnostic distinguishes:
- RAW_ZERO_FINAL_ZERO: raw model-grid span already zero.
- RAW_POSITIVE_FINAL_ZERO: a positive raw span was reported as zero later; causal
  attribution requires further separate analysis (not assumed to be rounding).
- RAW_ZERO_FINAL_POSITIVE: later processing reports positive time; this is not
  independent acoustic evidence.
- RAW_POSITIVE_FINAL_POSITIVE: both widths positive; neither is proof of accuracy.

The observer never calls inference, so an integration explicitly scopes its already
authorized call and obtains official final words afterward. There is a bounded
evidence budget (4096 rows, 65536 pairs, max 16 calls, default 8); mismatched group,
token coverage, provenance, grid or order, incomplete capture and caller exceptions
are rejected. Existing profiler is not displaced. Profile only handles the current
thread; it is not an all-thread tracer. Callbacks are explicitly restored to None
because entry requires no existing profile. This is not a sandbox or security barrier.
Do not hand it arbitrary untrusted objects or run unknown code; the source model
adapter is trusted and needs exact runtime verification first. Input length capped to
57,600,000 samples. Diagnostic error classes are reported without private traceback.

Example wiring (not an executed inference example):
```python
from alignment_evidence import Observer, classify
# model and input must already be trusted and pinned. No install/load here.
observer = Observer(model, model.find_alignment.__func__.__code__,
    model.add_word_timestamps.__func__.__code__, input_sha256=decoded_input_sha,
    input_samples=decoded_sample_count, runtime_sha256=runtime_manifest_sha,
    model_sha256=model_manifest_sha)
# The owner explicitly authorizes any actual caller operation separately.
# with observer: perform_the_already_authorized_operation()
# diagnostic = observer.receipt()
# Only if CAPTURED_DIAGNOSTIC_ONLY, compare exact unchanged final atom sequence:
# classify(diagnostic["groups"], actual_final_rows,
#          sample_rate=16000, input_samples=decoded_sample_count)
```

Receipts contain recognized speech/token data and source digests: treat them as private
media-derived evidence; never publish or include in generic source distributions.
Source/test fixtures are entirely invented, no real transcript, file path or
calibration evidence. Tests do not import or invoke faster-whisper, CT2, or audio.
Production release, strict timing qualification and independent alignment all remain
unchanged. Any deployed integration requires separate review and native proof.

Run locally:
```sh
PYTHONDONTWRITEBYTECODE=1 python -m unittest -v test_alignment_evidence
sha256sum -c SHA256SUMS
```

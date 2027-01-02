# Caption orthography candidate (source-only, not deployed)

The isolated baseline contains two exact frozen source files. The candidate
patch changes only the comparison tokenizer and script alignment at caption
construction; the authoritative script is never rewritten. U+2019 and U+0027
are equivalent for word comparison, and the visible spelling comes from the
authoritative original. No apostrophe omission or lexical substitution is
allowed. The caption font's real glyph metrics were tested (not rasterized).

A standalone decimal such as 12.5 is a single token and a single display atom.
The strict path accepts it only if the independent ASR already provides one
literal decimal row with a valid observed positive interval. No word timings
are invented, merged or interpolated. Split/spelled decimals, multiword rows,
changed values and ambiguous signed/suffixed/chained forms fail closed. The
separate author/spoken-token ledger advisory is not wired into this candidate;
even a claimed ledger cannot authorize a split/spelled form here.

ASCII legacy fixtures were compared byte-for-byte against the baseline ASS
and report outputs, including compounds, contractions, single-digit equivalence,
multi-digit values and colon ratios. 20 synthetic tests passed; 14 existing
recipe-contract tests ran unchanged against the original starter. The latter
are not caption-specific tests. No original engine files were changed.

No ASR/model execution, actual media, production qualification, install,
remote upload, listening or deployment occurred during the source-only phase. The original
source lock and production gate remain in effect. The isolated candidate
requires independent owner review, compatible dependency/lock regeneration
and actual native validation before any future deployment. The separate
held media and word-clock failures are unaffected.

## Bounded native synthetic follow-up

The separately approved follow-up rendered five small 540×960 native-clock
samples at frames 4, 28, 40, 52 and 75 (30 fps). All speech timestamps in this
fixture are invented positive-clock test data. No speech, actual ASR, or
real scene was processed. Visual inspection confirmed curly spelling,
literal decimal punctuation, complete active highlighting, and a blank
post-caption frame. Actual changed pixels remained in the scaled safe region.
The decimal's former white bounds and active amber bounds match exactly;
the paired caption footprint is unchanged. Interior contrast on the exact
solid test background was 9.798:1 amber and 15.417:1 white. This is not a
general edge-contrast, OCR, native 1080p or production validation result.

Portable invocation (run inside this lab; supply the locally verified pinned
font and Python dependency directory; no downloads or automatic installs):

```sh
# Verify all supplied proof/source bytes without any execution.
sha256sum -c SHA256SUMS

# Synthetic source regression suite, in a fresh test environment.
export APPROVED_FONT=/path/to/verified/Montserrat_700Bold.ttf
export PYTHONPATH="$PWD/candidate:/path/to/verified/python-dependencies"
export PYTHONDONTWRITEBYTECODE=1
python -B -m unittest -v test_candidate

# Optional deliberate reproduction: use a NEW isolated copy of the lab
# without native-proof/, create an empty native-proof directory there.
# The render refuses to overwrite existing output files.
# FFMPEG must match the pinned binary SHA in native_fixture.py.
export FFMPEG=/path/to/verified/ffmpeg
mkdir native-proof
python -B native_fixture.py
python -B native_measure.py
```

This public source candidate excludes local proof outputs and runtime logs. Generate only synthetic samples in a new isolated copy if needed. The described native proof was performed once on a synthetic fixture, not on a production reel. The candidate is not merged into a live engine.

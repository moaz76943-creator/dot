"""Data-only forced-alignment evidence checker; never performs alignment."""
from fractions import Fraction
import re

SHA = re.compile(r"[0-9a-f]{64}\Z")
MAX_WORDS = 256
MAX_SYMBOLS = 64
MAX_SAMPLE_COUNT = 192000 * 600


def _require(condition, code):
    if not condition:
        raise ValueError(code)


def _digest(value):
    return type(value) is str and len(value) == 64 and SHA.fullmatch(value) is not None


def _int(value, lo, hi):
    return type(value) is int and lo <= value <= hi


def _label(value):
    return (type(value) is str and 1 <= len(value) <= 80 and
            all(c.isprintable() and not c.isspace() for c in value))


def _fields(obj, names):
    return type(obj) is dict and len(obj) == len(names) and set(obj) == set(names)


def _span(obj, end):
    return (type(obj) is list and len(obj) == 2 and
            _int(obj[0], 0, end) and _int(obj[1], 0, end) and obj[0] < obj[1])


def _range(obj, end):
    return (type(obj) is list and len(obj) == 2 and
            _int(obj[0], 0, end) and _int(obj[1], 0, end) and obj[0] <= obj[1])


def _outside_distance(point, bounds):
    return max(Fraction(0), bounds[0] - point, point - bounds[1])


def check(receipt):
    """Return only HOLD or advisory evidence consistency, not approval."""
    try:
        return _check(receipt)
    except (ValueError, TypeError, KeyError, OverflowError) as exc:
        # Avoid exposing arbitrary source-derived strings.
        return {"status": "HOLD", "reason": str(exc) if
                type(exc) is ValueError and str(exc).startswith("E_")
                else "E_INVALID_RECORD", "production_approval": False}


def _check(r):
    _require(_fields(r, ("source_sha256", "analysis_sha256",
                         "mapping_receipt_sha256", "raw_path_sha256",
                         "transcript_receipt_sha256", "annotation_receipt_sha256",
                         "calibration_receipt_sha256", "score_threshold", "score_direction", "source_rate_hz",
                         "source_samples", "analysis_rate_hz", "analysis_samples",
                         "analysis_start_source_sample", "attestations", "words",
                         "independent_transcript", "path")), "E_SCHEMA")
    for key in ("source_sha256", "analysis_sha256", "mapping_receipt_sha256",
                "raw_path_sha256", "transcript_receipt_sha256",
                "annotation_receipt_sha256", "calibration_receipt_sha256"):
        _require(_digest(r[key]), "E_MISSING_DIGEST")
    _require(r["transcript_receipt_sha256"] != r["raw_path_sha256"] and
             r["annotation_receipt_sha256"] != r["raw_path_sha256"] and
             r["annotation_receipt_sha256"] != r["transcript_receipt_sha256"],
             "E_INDEPENDENCE")
    sr, ar = r["source_rate_hz"], r["analysis_rate_hz"]
    ns, na = r["source_samples"], r["analysis_samples"]
    offset = r["analysis_start_source_sample"]
    _require(_int(sr, 8000, 192000) and _int(ar, 8000, 192000) and
             _int(ns, 1, MAX_SAMPLE_COUNT) and _int(na, 1, MAX_SAMPLE_COUNT) and
             _int(offset, 0, ns), "E_SAMPLE_CLOCK")
    _require(Fraction(na * sr, ar) + offset <= ns, "E_ANALYSIS_OUTSIDE_SOURCE")
    threshold, direction = r["score_threshold"], r["score_direction"]
    _require(_int(threshold, -10**12, 10**12) and
             type(direction) is str and direction in ("HIGHER", "LOWER"),
             "E_SCORE_CALIBRATION")
    mandatory = ("source_mapping_verified", "independent_transcript_verified",
                 "independent_annotation_verified", "raw_path_verified",
                 "known_transcript_not_used_for_independent_check",
                 "positive_negative_calibration_verified")
    _require(_fields(r["attestations"], mandatory) and
             all(r["attestations"][name] is True for name in mandatory),
             "E_PROVENANCE")
    words, transcript, paths = r["words"], r["independent_transcript"], r["path"]
    _require(type(words) is list and 1 <= len(words) <= MAX_WORDS and
             type(transcript) is list and len(transcript) == len(words) and
             type(paths) is list and len(paths) == len(words), "E_WORD_COUNT")
    prev_analysis_end = 0
    prev_annotation_end = 0
    per_word = []
    for i, (word, heard, path) in enumerate(zip(words, transcript, paths)):
        _require(_fields(word, ("token", "symbols", "annotation_start",
                               "annotation_end", "annotation_state")) and
                 _label(word["token"]) and _label(heard) and heard == word["token"],
                 "E_TRANSCRIPT")
        _require(word["annotation_state"] == "INDEPENDENT_SUPPORTED",
                 "E_ANNOTATION_UNSUPPORTED")
        astart, aend = word["annotation_start"], word["annotation_end"]
        _require(_range(astart, ns) and _range(aend, ns) and
                 astart[1] < aend[0] and astart[0] >= prev_annotation_end,
                 "E_ANNOTATION_RANGE")
        # Wide or contradictory manual uncertainty is not a loophole.
        _require(Fraction(astart[1] - astart[0], sr) <= Fraction(18, 100) and
                 Fraction(aend[1] - aend[0], sr) <= Fraction(18, 100),
                 "E_ANNOTATION_UNCERTAINTY")
        prev_annotation_end = aend[1]
        _require(type(word["symbols"]) is list and
                 1 <= len(word["symbols"]) <= MAX_SYMBOLS and
                 all(_label(x) for x in word["symbols"]), "E_EXPECTED_SYMBOLS")
        _require(_fields(path, ("word_index", "token", "symbols",
                               "negative_evidence")) and
                 type(path["word_index"]) is int and path["word_index"] == i and
                 path["token"] == word["token"], "E_PATH_ORDER")
        _require(path["negative_evidence"] == "NO_OMISSION_INSERTION_CONFUSABLE_OR_NOISE",
                 "E_NEGATIVE_EVIDENCE")
        spans = path["symbols"]
        _require(type(spans) is list and len(spans) == len(word["symbols"]),
                 "E_SYMBOL_COUNT")
        first = None
        for expected, span in zip(word["symbols"], spans):
            _require(_fields(span, ("symbol", "analysis_span", "origin",
                                    "support", "calibration_state", "support_score")) and
                     span["symbol"] == expected, "E_SYMBOL_MISMATCH")
            _require(span["origin"] == "RAW_ACOUSTIC_PATH" and
                     span["support"] == "SUPPORTED" and
                     span["calibration_state"] == "ABOVE_CALIBRATED_SUPPORT",
                     "E_UNSUPPORTED_SYMBOL")
            score = span["support_score"]
            _require(_int(score, -10**12, 10**12) and
                     (score >= threshold if direction == "HIGHER" else score <= threshold),
                     "E_SCORE_BELOW_CALIBRATION")
            bounds = span["analysis_span"]
            _require(_span(bounds, na) and bounds[0] >= prev_analysis_end,
                     "E_SPAN_ORDER_OR_LENGTH")
            if first is None:
                first = bounds[0]
            prev_analysis_end = bounds[1]
        start = Fraction(first * sr, ar) + offset
        end = Fraction(prev_analysis_end * sr, ar) + offset
        # Error is separation from independently declared boundary interval,
        # not from a fictional midpoint. Keep exact rational comparisons.
        errors = [_outside_distance(start, astart) / sr,
                  _outside_distance(end, aend) / sr]
        _require(max(errors) <= Fraction(180, 1000), "E_BOUNDARY_DISAGREEMENT")
        per_word.append({"word_index": i,
                         "outside_annotation_ms": [float(e * 1000) for e in errors]})
    return {"status": "ADVISORY_EVIDENCE_CONSISTENT",
            "production_approval": False, "words_checked": len(words),
            "boundary_tolerance_ms": 180, "diagnostics": per_word,
            "scope": "DECLARED_EVIDENCE_ONLY; authenticity and speech identity not certified"}

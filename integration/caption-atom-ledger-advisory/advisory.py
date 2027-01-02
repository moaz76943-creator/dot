"""Validate an explicit caption-atom ledger; never infer pronunciation/timing."""
from fractions import Fraction
import re

MAX_TOKENS = 2048
MAX_LABEL = 120
SHA = re.compile(r"[0-9a-f]{64}\Z")


def _need(condition, code):
    if not condition:
        raise ValueError(code)


def _fields(obj, keys):
    return type(obj) is dict and len(obj) == len(keys) and set(obj) == set(keys)


def _digest(x):
    return type(x) is str and len(x) == 64 and SHA.fullmatch(x) is not None


def _integer(x, lo, hi):
    return type(x) is int and lo <= x <= hi


def _label(x):
    return (type(x) is str and 1 <= len(x) <= MAX_LABEL and
            all(c.isprintable() and not c.isspace() for c in x))


def _same(a, b):
    # Only compare apostrophe encoding. Never change returned source text.
    return _label(a) and _label(b) and a.replace("\u2019", "'") == b.replace("\u2019", "'")


def _array(x):
    return type(x) is list and 1 <= len(x) <= MAX_TOKENS


def _interval(x, bound):
    return (type(x) is list and len(x) == 2 and _integer(x[0], 0, bound) and
            _integer(x[1], 0, bound) and x[0] < x[1])


def check(receipt):
    try:
        return _check(receipt)
    except (ValueError, TypeError, KeyError, OverflowError) as exc:
        return {"status":"HOLD", "reason": str(exc) if
                type(exc) is ValueError and str(exc).startswith("E_")
                else "E_INVALID_RECORD", "production_approval":False}


def _check(r):
    _need(_fields(r, ("source_sha256", "source_rate_hz", "source_samples",
                     "caption_contract", "author_ledger", "independent_transcript",
                     "raw_observed_path")), "E_SCHEMA")
    source = r["source_sha256"]
    sr, size = r["source_rate_hz"], r["source_samples"]
    _need(_digest(source) and _integer(sr, 8000, 192000) and
          _integer(size, 1, sr * 600), "E_SOURCE_CLOCK")
    contracts = (("caption_contract", ("receipt_sha256", "source_sha256", "verified", "atoms")),
                 ("author_ledger", ("receipt_sha256", "source_sha256", "verified", "caption_contract_sha256", "atoms")),
                 ("independent_transcript", ("receipt_sha256", "source_sha256", "verified",
                                              "independent_of_author_expansion", "tokens")),
                 ("raw_observed_path", ("receipt_sha256", "source_sha256", "verified",
                                         "source_sample_clock_verified", "independent_transcript_sha256", "rate_hz",
                                         "source_samples", "tokens")))
    digests = set()
    for key, fields in contracts:
        c = r[key]
        _need(_fields(c, fields) and _digest(c["receipt_sha256"]) and
              c["source_sha256"] == source and c["verified"] is True,
              "E_STALE_OR_UNVERIFIED")
        _need(c["receipt_sha256"] not in digests, "E_RECEIPT_INDEPENDENCE")
        digests.add(c["receipt_sha256"])
    cc, ledger = r["caption_contract"], r["author_ledger"]
    transcript, observed = r["independent_transcript"], r["raw_observed_path"]
    _need(ledger["caption_contract_sha256"] == cc["receipt_sha256"] and
          observed["independent_transcript_sha256"] == transcript["receipt_sha256"],
          "E_STALE_REFERENCE")
    _need(transcript["independent_of_author_expansion"] is True, "E_TRANSCRIPT_INDEPENDENCE")
    _need(observed["source_sample_clock_verified"] is True and
          type(observed["rate_hz"]) is int and observed["rate_hz"] == sr and
          type(observed["source_samples"]) is int and observed["source_samples"] == size,
          "E_OBSERVED_CLOCK")
    display, mapping = cc["atoms"], ledger["atoms"]
    heard, path = transcript["tokens"], observed["tokens"]
    _need(all(_array(item) for item in (display, mapping, heard, path)) and
          len(display) == len(mapping) and len(heard) == len(path), "E_COUNT")
    prev_end = 0
    for i, (token, span) in enumerate(zip(heard, path)):
        _need(_label(token) and _fields(span, ("index", "token", "sample_span",
               "origin", "support", "confidence")) and type(span["index"]) is int and
              span["index"] == i and _same(token, span["token"]), "E_OBSERVED_ORDER")
        _need(span["origin"] == "RAW_OBSERVED" and span["support"] == "SUPPORTED" and
              span["confidence"] == "INDEPENDENTLY_CALIBRATED_SUPPORTED",
              "E_UNSUPPORTED_TIMING")
        bounds = span["sample_span"]
        _need(_interval(bounds, size) and bounds[0] >= prev_end, "E_SPAN")
        prev_end = bounds[1]
    cursor = 0
    derived = []
    for i, (atom, item) in enumerate(zip(display, mapping)):
        _need(_label(atom) and _fields(item, ("atom_index", "display_atom",
              "spoken_tokens", "spoken_range")) and type(item["atom_index"]) is int and
              item["atom_index"] == i and _same(item["display_atom"], atom), "E_DISPLAY_ATOM")
        tokens, indices = item["spoken_tokens"], item["spoken_range"]
        _need(_array(tokens) and _interval(indices, len(heard)) and
              indices[0] == cursor and indices[1]-indices[0] == len(tokens),
              "E_RANGE_COVERAGE")
        for token, actual in zip(tokens, heard[indices[0]:indices[1]]):
            _need(_same(token, actual), "E_SPOKEN_IDENTITY")
        start = path[indices[0]]["sample_span"][0]
        end = path[indices[1]-1]["sample_span"][1]
        # The enclosing interval is derived, not an assertion of continuous sound.
        derived.append({"atom_index":i, "display_atom":atom,
                        "author_display_atom":item["display_atom"],
                        "declared_spoken_tokens":tokens[:],
                        "observed_spoken_tokens":[p["token"] for p in path[indices[0]:indices[1]]],
                        "independent_transcript_tokens":heard[indices[0]:indices[1]],
                        "spoken_range":indices[:], "enclosing_source_samples":[start,end],
                        "enclosing_seconds_rational":[str(Fraction(start,sr)),str(Fraction(end,sr))]})
        cursor = indices[1]
    _need(cursor == len(heard), "E_RANGE_COVERAGE")
    return {"status":"ADVISORY_LEDGER_CONSISTENT", "production_approval":False,
            "source_sha256":source, "source_rate_hz":sr, "atoms":derived,
            "scope":"DECLARED_EVIDENCE_ONLY; no inferred pronunciation or speech certification"}

# Reversible QA evidence packet (isolated lab)

**PASS_SYNTHETIC_REVERSIBLE_ONLY / HOLD_PRODUCTION_INTEGRATION.**
A small standard-library Python codec for agent-facing copies of structured QA
receipts. Inspiration: library's Headroom narrow repeated-JSON result, but this is
original code and does not install or intercept model traffic. No model calls,
network, compression proxy, MCP activation, or manager/approval changes.

## Contract and use
- Input is bytes containing a JSON array of 1–10,000 nonempty receipt objects.
  Output is canonical UTF-8 JSON bytes with count, canonical source SHA256,
  ordered group indices and groups of columns by exact sorted key-set. Columns
  choose dictionary+integer ids only if smaller than direct values.
- Row order, missing vs null, boolean vs integer, scalar/nested values, all
  status/reason fields and source hashes are preserved. No status is interpreted
  or promoted; no filtering. Raw source files are never overwritten or compacted.
- Canonical means this Python codec's sorted-key, compact UTF-8 JSON profile,
  **not RFC 8785 and not lossless raw whitespace or original numeric spelling**.
  Safe integer range ±(2^53−1), finite floats whose decimal value matches their
  binary64 shortest roundtrip spelling; reject underflow/precision collapse.
  Same canonical input yields identical packets.
- Decoder revalidates exact schema, all row/group/count/index relationships,
  dictionary ambiguity, UTF-8, duplicate object keys, numeric precision, depth,
  node/array/object/string/byte limits, reconstructed size, canonical digest and
  deterministic packet representation before returning any data. Each packet
  is capped at 8MiB and reconstruction at 8MiB. No arbitrary objects are accepted
  at the bytes input boundary. Larger valid sets can be split by trusted caller.
- An embedded SHA detects accidental/corrupt substitutions retaining old hash;
  it is **not authentication**. Use the optional independently trusted canonical
  source hash for identity checks. A self-consistent forgery is not authorization.
  The canonical digest must not be substituted for the authoritative raw-file
  hash. Retain the originals and all existing release/approval gates.

Example for a separately sanctioned agent context projection:
```python
from evidence_packet import pack,unpack
small=pack(receipt_copy_bytes)
canonical_verified=unpack(small,expected_source_sha256=trusted_canonical_hash)
```
A human-readable packet can be interpreted by the receiving agent, but the
deterministic decoder (not an LLM) verifies exact recovery. If existing
small reports are more readable, use them. No automatic escalation on HOLD.
Do not send sensitive evidence outside its authorized audience merely because
the packet is smaller.

## Actual benchmark
Run `python -m unittest -v test_evidence_packet.py` and
`python benchmark.py`. All 18 synthetic tests passed, including duplicate keys,
corrupt hash, wrong counts/indices, altered status, ambiguous dictionaries,
missing/null and mixed groups, non-finite/precision loss, expansion cap and
noncanonical representation. In one Python 3.12.16 run, 1,000 representative
original synthetic QA records (600 PASS, 200 FAIL, 200 HOLD) shrank canonical
676,480 bytes to 140,026 bytes (79.30% smaller), encode 57.7ms/decode 57.0ms.
The restored canonical SHA matched exactly, a second encode was identical,
and every status/reason/source hash survived. See BENCHMARK.json.
**Byte count only, not measured model tokens, audience quality, or production
performance.** No private receipts were loaded. A future independent real
sample using authorized redacted evidence should verify size, usability and
total context/latency versus the current lean handoff before adoption.

## Selected actual public proof demonstration

One previously recorded public clean release proof was read unchanged: `integration/release-clean-proof/4048eb7-proof.json`. Its source file SHA256 is `fecf204faeb132a12051708d31850e7b2aa97cd5097ff3e0e2f3d42ec71b6c29`. Selection was every row of the default and native check arrays, preserving order and all original fields, with phase added: 109 default + 110 native = 219. The selected canonical data was 18,311 bytes, packet 5,724 bytes (68.74% reduction); encode 2.424ms, decode 2.689ms. Original and restored canonical SHA256 match exactly, second encoding is identical. See `MEASURED-PROOF.json`. This proves the selected actual public rows only, not the full release report, new check execution, measured model tokens or production throughput. The source is unchanged and remains authoritative; production integration remains HOLD.

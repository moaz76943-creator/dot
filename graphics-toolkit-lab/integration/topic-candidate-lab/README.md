# Offline topic candidate retrieval — isolated lab
Original standard-library lexical search. No network, API keys, local project reads on import, external dependency, reservation, publication, or approval. It never chooses a winner or merges topics. Every reply is HOLD_PRIVATE_IN_FLIGHT_UNKNOWN, because the supplied index cannot prove private work is absent.

Use caller-provided explicitly authorized metadata (concept_id, up to 8 aliases, 180 chars). Exact stable concept identity ranks first; then Arabic diacritic/hamza and English spelling/orthographic normalization; then shared-token Jaccard + bounded character overlap. Cross-language matches require known aliases explicitly attached to the same concept when building the index. No automatic translation or semantic inference. Generic shared terms can admit distinct concepts, intentionally visible as flagged candidates. A reviewer checks claim, object, mechanism and intended payoff with source registry; no fuzzy score is a duplicate decision. Use stable canonical concept IDs from trusted registry, not guessed or title hashes. Local topic bank and private in-flight receipts must both be checked separately; use no candidate result as evidence that a slot is available.

## Run locally in this isolated directory
python -B -m unittest -v test_topic_candidates.py

python -B benchmark.py

Benchmark receipt has 108 synthetic topic records (11 planted examples + 97 easy distractors), 15 one-positive queries and 5 negatives with lexical neighbors. Exact normalized alias baseline is deliberately stronger than raw string equality. All candidate lists and labels appear in receipt; timings are actual one local CPU run, not production throughput or promised time savings. Candidate matches distinct near neighbors (lower precision) rather than silently discarding useful recall. Test corpus not representative of actual private catalog, labels hand-designed. No cross-topic inference or approval. C029 is a public allocation ID used as a fixture; other S-/F- IDs are invented. Review title overlap as possible duplicate, never automatically allocate.

The adapter additionally rejects duplicate IDs from fabricated indices and bounds alias-pair comparisons to 50,000 per request (reject rather than produce misleading partial results). 11 tests pass. Original code is MIT.

Actual-data proof: `ACTUAL-PUBLIC-PROOF.json` queries five hand-written cases against the exact public 108 assignments and 11 holds (119 distinct IDs). Four expected candidates were returned, including three Arabic paraphrases missed by exact title matching; the unrelated case returned none. This is a narrow demonstration on actual public metadata, not general semantic accuracy or proof of no private duplicate.

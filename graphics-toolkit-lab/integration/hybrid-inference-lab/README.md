# Hybrid inference REQUEST CONTRACT — dry-run only

**Status: OFFLINE/HYPOTHETICAL. No paid provider research, activation, API calls, API keys, installation, deployment, GPU execution, actual reel generation or spending.** The user expressed interest in possibly testing GPU later but has not authorized a purchase. Current free toolkit work stays separate. Even a matching approval reference cannot make this lab dispatch; no provider adapter exists.

## Contract and verified inputs

`parse_payload(raw)` accepts at most 1 MiB of JSON text/bytes, rejects duplicate keys and nonfinite values. `plan_batch` takes strict batch schema plus separate caller-trusted model, asset and approval registries and explicit canonical UTC check time. This is a dry-run calculator, not a network client or price lookup.

- Batch: version 0.1, batch ID, fps 30 scene clock, USD, strict integer cap 1–500 cents, maximum retries 0–2, auto_refill=false, optional approval ID, 1–30 requests.
- Request: opaque scene ID, absolute half-open start/end frame (non-overlap, gaps allowed for non-inference scenes), existing scene/receipt input SHA, explicitly allowed model/mode/resolution/duration and model-supported seed, reviewed prompt ID+SHA, ordered verified source image IDs+SHA, retry limit. IDs are only bounded opaque ASCII tokens, not URLs, paths, credentials or provider API endpoints. No raw prompt or arbitrary command accepted. Same content identity duplicate request refused. Scene clock duration is not a promise about eventual clip metadata.
- Trusted model record: provider/model ID, revision/capability/rights review SHA, commercial permission and explicit supported seed bounds, verified quote SHA + issue/expiry UTC + all-charges-covered flag, exact capability rows including mode, resolution, duration in 30fps scene frames, exact source image count and explicit price basis. Unknown price, unsupported capability, stale quote, unverified rights/seed or missing charge coverage reject. No extrapolation to arbitrary model versions.
- Trusted assets: separate verified prompt or image provenance and rights, exact bytes SHA. Image-to-video requires explicit approved image(s); text-only mode requires none. The dry-run assumes the registry came from an independently verified artifact/rights review; it does not itself inspect or fetch content.
- Trusted approval registry: explicit external owner-approved/signature-verified receipt, exact batch intent SHA, USD, max cents, evidence SHA and valid issue/expiry timestamps. Intent SHA binds all requested content, scene clock, seed, retries, cap and used model/asset registry records, including quote. The plan will not accept a self-declared approval or signature field in batch JSON. This lab does **not** perform cryptographic signature verification or possess an approval authority; a trusted independent approval process would have to supply the verified receipt. No receipt is assumed or created for the actual user here.

## Conservative cost calculation

All pricing is integer **micro-US dollars** (1 USD = 1,000,000 microusd, 1 cent = 10,000 microusd).

- GPU-hour: rate per GPU hour × exact GPU count × per-attempt billed milliseconds, with `setup_ms + observed/planned runtime_ms` rounded upward to declared billing quantum; separate setup fee and minimum usage charge.
- Output-second: rate × requested output duration in seconds, rounded upward to billing quantum; explicit setup fee and minimum usage charge. No GPU runtime estimate is invented.
- Per-clip: exact price per attempt, explicit setup fee and minimum usage charge; no billed runtime invented.
- Round each attempt upward to whole cents conservatively. Optimistic cost = one successful attempt; worst-case = all permitted retries plus initial attempt, fully billed including each attempt's setup/minimum, using explicit worst runtime. Sum across all requests. If worst exceeds the batch cap, state is HOLD and no retries/scale reductions happen automatically. No auto-refill.
- Unknown other charges (storage/egress/tax/setup/failure billing etc.) mean the quote is incomplete and the planner must refuse. If a provider cannot enforce an actual maximum run duration and monetary ceiling, no production deployment may infer a hard cap from this calculator; estimated runtime is not a guaranteed bill. Real provider spend requires an independently enforced provider quota/billing limit and exact owner authorization.

Plan result always reports `actual_spend_cents:0`, `provider_api_calls:0`, `gpu_execution:false`, `dispatch_authorized:false`. Missing/mismatched/expired approval is separately identified. Even a matching approval reference is marked **DRY_RUN_ONLY**. A hypothetical approval test fixture is not real consent.

## Actual fixture tests (not real market prices)

`nice -n 15 python -m unittest -v test_hybrid_budget.py` — **10/10 PASS**, 0.008s observed, standard library only. Includes setup and fully billed retries, exact $5 worst-case cap versus 1-cent over-cap rejection, output-second billing rounded up, rejected unknown/stale quotes/model rights/source digest/mode/seed/image-count mismatch, invalid URLs/IDs, duplicate/noncontiguous overlap, no auto-refill, no dispatch even on matching synthetic approval, invalid/mismatched approval. A network/process mock verifies no call even under that test approval. No provider SDK or HTTP code in module.

Hypothetical fixture: $2/GPU-hour, 1 GPU, 20s setup, 60s optimistic/100s worst generation, 1s billing quantum, $0.01 setup fee, two allowed retries. One 5-second output's modeled optimistic **$0.06**, worst **$0.24**. A separate hypothetical $2.50-per-clip case with one retry fits exactly $5.00 and rejects a $4.99 cap. These are arbitrary test rates, not offers or predictions. Real prices and runtime remain unknown. Example output `example-report.json` has no owner approval and no payment.

## Future controlled test only if explicitly authorized

If the person later specifically requests a paid $5 test, independently verify a real current quote/model rights and exact capability, actual source/scene hashes and provider enforcement, generate a dry-run plan with worst charge <= approved amount, and obtain explicit approval bound to the exact intent/cap. Never infer authorization from interest in GPU pricing or from this fixture. The free workflow need not wait for paid service. This lab never sends requests.

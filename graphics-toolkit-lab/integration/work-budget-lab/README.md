# CPU lab work-budget optimizer — original, local, deterministic

**Status:** measured planner tests only. No reel rendering, network, package installation, production registration, publishing, or execution of caller data.

## Why

A sequential render order wastes available CPU while long shots monopolize it. This planner constructs a bounded, dependency-aware *forecast* from already observed task costs and current reservations. It prefers higher critical-path work, then higher individual measured cost, then earlier presentation frame and ID as deterministic tie-breakers. It fills available slots without exceeding declared resource budgets. Presentation order remains absolute frame order regardless of execution order.

- Absolute half-open 30fps frame intervals, 1–1800 total frames, <=80 tasks; reject gaps, overlap, duplicates, missing dependencies or cycles.
- Five resource axes: workers, CPU slots, browser slots, memory MB, expensive-shot slots. A task is one worker; expensive is 0/1. Reserve every active task exactly as observed. Other batches are explicit external reservations. Existing work is never interrupted to meet a changed lower budget; new work waits until the resource vector fits.
- Only primary route eligible. Unknown route, unknown cost, excessive resources, stale active input, unknown active release or held prerequisites isolate affected work. Independent tasks still forecast. Full makespan is null when any task is held; no invented runtime for missing measurements.
- Content-addressed cache reuse requires exact task/input digest plus independent actual output digest match; a stale/incomplete/mismatched receipt becomes a cache miss (not accepted). Cached dependencies still respect graph order. Active work takes precedence over cache: never launch it again.
- Resume from fresh verified receipts and active reservations; active input/claimed resource mismatch quarantines result, but keeps the currently running reservation. Unknown completion reserves resources throughout the forecast without pretending a release time.
- Future starts are **forecast only**. `launch_authorized` is always false; actual worker must re-read authoritative shared resource ledger and exact cache receipts, acquire lock, and replan before starting. One global scheduler/lock is required across production cycles; duplicate launch prevention cannot be guaranteed by a stateless planner alone.

## Input contract

`loads(payload)` accepts text/bytes JSON, max 1 MiB. `optimize(plan)` accepts validated in-memory dict. No arbitrary paths, commands, URLs or source text.

Root fields: `fps,total_frames,tasks,budget,active,external_active,cache_receipts,verified_outputs`.
Resource dict: `{"workers":1,"cpu":2,"browser":1,"memory_mb":256,"expensive":1}`.
Task fields:
```json
{
  "id":"shot-A",
  "start_frame":0,
  "end_frame":60,
  "deps":[],
  "renderer":"primary",
  "input_sha256":"<trusted complete input SHA256>",
  "cost":{"seconds":43.6,"evidence_sha256":"<observed cost receipt SHA256>","scope":"observed_shot"},
  "resources":{"workers":1,"cpu":2,"browser":1,"memory_mb":256,"expensive":1}
}
```
The literal values in angle brackets are placeholders. Cost is either null or a finite positive observed value (<=3600 seconds), declared scope `observed_fixture` or `observed_shot`. Do not transfer a gear fixture's timing to a different shot as if measured. Estimates based on untested profiles remain null. The example duration is illustrative, not a measurement of shot-A.

Active entry: `id,input_sha256,remaining_seconds,resources`; remaining may be null (unknown release). External reservation entry: `id,remaining_seconds,resources`; its ID must be distinct from every current task. Cache receipt entry: `id,input_sha256,output_sha256`; `verified_outputs` is a **separate authoritative map** task ID→actual independently verified output SHA. Trust must come from immutable source/runtime closure, verified bytes, and mechanical QA (e.g. shot-cache receipts); an untrusted caller asserting hashes cannot prove actual provenance. Scheduler does not open files.

Result fields: `assembly_order` keeps original clock; `timeline` records projected work, reuse, continuation and external reservations; each row has launch=false, start/end or unknown. `ready_now_candidates` is a tentative set, never execution approval. `hold` reasons, rejected cache IDs, unknown measurements and projected makespan are explicit. `actual_runtime_seconds` is always null.

## Measured fixture

`nice -n 15 python -m unittest -v test_work_budget.py`: **9/9 tests PASS**, 0.028s.

Synthetic five-shot task costs (4,3,2,2,1 seconds) with a dependency graph, one expensive slot and bounded memory/CPU/browser/workers:
- Sequential forecast **12.0s**, bounded two-worker forecast **6.0s**.
- Independent test asserts capacities at event boundaries and dependency start/end precedence; frame sequence unchanged.
- 200 identical actual re-plans checked deterministically in **0.0251s**.
- Tests: verified cache hit vs stale input/wrong output, route/cost/resource and downstream holds, active continuation, changed input preserving active reservation, unknown release, external batch reservation, cyclic/gap/malformed inputs and overcommitted existing work.

The 2× projected ratio is a synthetic arithmetic fixture, **not** measured reel throughput or a guarantee. CPU resource costs interact and real shots may be slower under contention; recompute from measured wall/peak resource evidence before scaling. The planner is greedy critical-path list scheduling, not a mathematically optimal RCPSP solver. It does not preempt, render, or split scenes. Mechanical/creative QA and actual execution logs remain mandatory.

## Safe integration

1. Produce validated scene plan from scene-planner and real compiler/runtime closure hashes; classify route and measurement freshness.
2. Read global active reservation ledger under lock. Include already-running jobs from previous cycles and other batches. Verify cache receipts and actual output hashes independently. If active release/cost unknown, hold affected task without inventing a duration.
3. Optimize to suggest available work; before starting, atomically acquire global resources and per-content/job lock, recheck readiness/receipts, run trusted renderer. Do not use forecast finish time as actual completed dependency. On real completion/failure, release reservation; store evidence and replan. Only exact cache matches may be reused.
4. Assemble by original absolute frame clock and validate segment order/timing/pixels, not forecast order. This planner cannot bypass the production renderer's safety/QA/approval gates.

Original stdlib code under the toolkit performance MIT license.

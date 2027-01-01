# Resource admission and authoritative lease CAS (dry-run only)

Original MIT Python/std-lib module. This is a **new admission layer**, not another
scheduler, cache or ledger. Existing `work-budget-lab` simulates shot timelines,
workers/CPU/browser/memory/expensive occupancy but has no disk cap or atomic
cross-batch admission. `receipt-planning-lab` verifies immutable outputs and
single-flights per-cache-entry; `agent-handoff-lab` expects an existing authoritative
lease, but neither allocates shared capacity before a job starts. A later timer
or duplicate request therefore needs an explicit manager-side admission decision.

## Manager contract

Call `propose(snapshot, sample, requests, now_ms=...)` with an authenticated,
authoritative immutable view loaded under the manager's real ledger lock:

- `snapshot`: monotone integer `revision` and bounded `leases` array. Each lease
  binds one opaque `job`, exact SHA-256 `content_key`, preallocated `lease_sha`,
  integer `attempt`, vector `resources`, and state `reserved`, `working`, or
  `release_unknown`. The input key must already bind full source/runtime/encoder
  closure from the existing receipt adapter; this module does not calculate media
  identity. Active state must be internally unique by job/key/lease or hold.
- `sample`: trusted, monotone `observed_ms`, `max_age_ms` (1–5000), `limit` (manager
  whole-pool ceiling), `available` (conservative host headroom for these resource
  units) and `reserve` safety buffer. Every vector carries integer `workers`,
  logical `cpu`, `ram_mib`, `disk_mib`; zero capacity is legal. Each admitted job
  reserves one worker plus its complete peak CPU/RAM/disk estimate. Resource
  budget is `min(limit, max(0, available - reserve))` componentwise. Active full
  peak reservations are additionally deducted, even if some capacity is already
  used now. This deliberately double-counts potentially consumed headroom to avoid
  over-allocating unknown remaining peak needs; it can underutilize a loaded host.
  Replace with a measured remaining-reservation model only after validation.
  The sample is externally measured/trusted; the module never reads process data,
  assumes that memory is free, forecasts actual runtime, or guarantees host safety.
- `requests`: at most 128, complete opaque job/key/lease/attempt/priority(0–100)/
  resource records. One unique lease ID per request. No commands, arbitrary paths,
  dispatch hooks, asset access, free-form instructions or external calls.

Decisions are stable priority then job ID. Existing exact job continues (or unknown
release HOLD), changed job identity/attempt/resources holds, another job with the
same active/newly proposed content key waits; no duplicate launch or fake cache-hit
credit. A held key does not stop unrelated jobs within budget. No lease expiry,
preemption, or reclaim: unknown release remains charged until the authoritative
manager independently proves completion/release. A stale capacity sample prevents
new proposals while preserving existing work; excess current reservations never
interrupt old jobs. Missing/ambiguous ledger or malformed request fails closed.

`compare_and_swap(snapshot, sample, requests, proposal, now_ms=...)` recomputes the
proposal against exact current snapshot/sample/request digests and freshness before
returning a pure **next-state value**. It rejects stale concurrent proposals,
modified data/flags, mismatched or expired observations; the caller must use actual
external CAS/transaction/lock and durably commit this state before dispatch. The
function does not perform atomic I/O, generate authenticated identities, sign or
verify role authority, issue a launch token, register a real job, create an output,
claim QA/cache reuse, release a job, or approve publication. All authorization flags
remain false. The manager must handle existing authoritative leases and actual
worker/process supervision. Do not create a competing local file ledger.

## Actual bounded synthetic test and benchmark

```
python -B -m unittest -v test_admission
nice -n 15 python -B benchmark.py
```

10 tests passed, including all four resource ceilings, disk safety buffer plus
active peaks, duplicate content in one batch/across active lease, stale measurement,
unknown release and changed attempt, stale/lost CAS and tampered proposal, invalid
IDs/booleans and over-capacity preservation. No real jobs launched. With 80 fixture
requests / 72 distinct keys, two existing leases and eight-worker/16-CPU/900MiB-RAM/
420MiB-disk limits, six new reservations proposed, six duplicate-content aliases
waiting, 68 waiting for capacity; total 8 workers/16 CPU/800MiB/400MiB. Three
independent current limits can reject a request even with free worker slots.

Actual low-priority timing 150 repeated pure proposals: median 0.532ms, p95 0.933ms;
150 pure next-state CAS calculations median 1.361ms, p95 2.460ms. These are measured
planner overhead on synthetic inputs, NOT real host capacity, worker startup, render
latency, throughput, or performance gain claims. `benchmark.json` captures the exact
receipt; no additional media or actual external ledger was involved. Only this
isolated module is added; production integration remains HOLD until the real manager
wires/authenticates the existing ledger and measures capacity/release behavior.

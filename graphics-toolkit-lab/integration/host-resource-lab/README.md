# Read-only host resource sample

Original MIT Linux/std-lib observation, no job dispatch, ledger writes, network,
spending, host configuration, renderer or process signalling. It complements
the pinned original admission dry-run; it is not a production capacity lease.
Exact admission.py SHA-256:
b746c90c1bc1cdeea938433923ffbea14adbea84f4d19f939fadb9aeb121cd46.

## Sampling rule

- Read process affinity (return count only), Linux MemAvailable,
  /proc/self/cgroup and /proc/self/mountinfo. Do not output CPU IDs, kernel
  cgroup paths, mount names, host identity or private filesystem paths.
- Use only the standard visible cgroup v2 mount and a provable complete
  ancestor chain. Parse each ancestor cpu.max (floor quota/period; fractional
  capacity under one becomes zero), intersect effective cpuset and actual
  affinity, then select the minimum. Missing, malformed or incomplete
  observations return zero CPU capacity, not host core count.
- Memory: minimum of MemAvailable and every finite visible cgroup max/high
  minus that ancestor's memory.current (clamped to zero). If any required
  ancestor or host observation is unavailable, return zero. Host available
  memory alone is diagnostic, not container headroom. Limits observed in a
  namespace cannot certify unobserved host ancestors.
- /tmp disk uses available-to-caller statvfs blocks in MiB. The caller volume
  availability is diagnostic only and never available to the render budget.
- Illustrative conservative fixture ceilings: 2 workers, 2 CPU slots, 1024
  MiB RAM, 512 MiB disk; reserves 1 CPU, 256 MiB RAM and 512 MiB disk.
  These are policy parameters for this experiment, not measured throughput
  or a chosen production allocation. The existing admission planner
  additionally deducts active reservations. Unknown capacity in any required
  dimension prevents new requests. No preempt/release/dispatch authority.
- A monotonic observation timestamp at first read and 5s expiry bind the
  sample. Sampling is a point observation; resource pressure can change
  immediately. Actual authority requires the real manager resource sampler,
  current ledger lock and exact admission transaction, not this report.

## Actual observed result

The environment exposes a unified cgroup identifier but no visible standard
cgroup2 mount. Thus CPU/RAM container capacity is unknown and conservatively
zero, even though 9 affinity CPUs and 4782 MiB host MemAvailable were visible.
Available /tmp was 1312 MiB at observation; reserved 512 MiB plus policy cap
are applied by pure admission. The caller workspace volume diagnostic was
only 908 KiB free; rendering there is prohibited. No raw cgroup/mount paths
or machine identifiers are in evidence.

Two synthetic requests against this actual sample both HOLD_RESOURCE_BUDGET.
Against a separate clearly synthetic known-capacity sample, the oversized
request HOLDs while the small request returns PROPOSE_RESERVATION_CAS_REQUIRED
—not persisted, not launched. This distinguishes unknown actual capacity
from a successful control and cannot imply real throughput.

Run `python -B -m unittest -v test_host_sample` (9/9 pass: nested CPU/memory,
inconsistent caps, missing ancestors, malformed/huge values, empty/disjoint
cpuset and incomplete mount). From a trusted operator working directory,
run `python -B evaluate_host.py` via its actual path to observe that directory's
volume diagnostic. Only the fixed /tmp available bytes enter the resource
sample. evidence.json captures the actual run, rounded monotonic elapsed_ms
(0 means below this integer-ms clock granularity, not zero work), exact
sample, synthetic comparison and false launch flags. No approval, benchmark
speed extrapolation, or production activation.

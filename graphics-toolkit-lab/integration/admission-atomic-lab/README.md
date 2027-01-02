# Private synthetic atomic admission CAS

Original toolkit MIT fixture, using the exact existing pure
admission-lab/admission.py (SHA-256
b746c90c1bc1cdeea938433923ffbea14adbea84f4d19f939fadb9aeb121cd46).
It illustrates a real local atomic write around the existing admission
contract, **not a second production ledger or worker dispatcher**.

Only a new owner-only 0700 direct /tmp fixture directory marked
SYNTHETIC_FIXTURE_ONLY is used by the test harness. Data cannot supply paths,
commands, code, external network references, or a renderer. No real job,
credentials, signature, agent identity, or approval is written. Job/content/
lease SHA/attempt and resource bounds are exactly the admission module's
existing contract, keeping the handoff state machine's authoritative identity
requirements. Nothing here creates a valid live reservation or role authority.

## Actual atomic protocol

1. Obtain private fixture lock via O_NOFOLLOW open and exclusive stdlib
   flock; inspect the existing 0600 regular canonical JSON snapshot under
   that lock. Reject unknown states, duplicate job/content/lease, ambiguous
   data, links, noncanonical bytes and oversized/nonregular files.
2. Compare expected revision AND canonical snapshot SHA. Run the existing
   pinned compare_and_swap with current monotonic milliseconds; exact
   request/sample/prior proposal binding and fresh sample required.
   No-op existing leases leave state unchanged. Stale overlapping
   proposals are rejected rather than retried under a new guessed lease.
3. Only for a changed legal next snapshot, write canonical UTF-8 JSON to a
   unique same-directory mode-0600 temporary file, flush+fsync, atomically
   replace snapshot via same directory fd, fsync directory, read back and
   compare exact state before success while holding lock. Dispatch remains
   false even after fixture's durable local write.
4. A process exit releases flock. If it died before replace, only an orphan
   private staging file remains; verified regular staging files in this
   owned fixture are removed under lock. The old authoritative state stays
   valid. If killed after replace+directory fsync, the completed snapshot
   is valid; stale replay cannot create another lease.

The implementation has no signal/kill import, fault-injection argument, or
termination path. In test-only forked children, the harness instruments the
actual replace call (before) or directory fsync completion (after), and the
child sends an exact boundary signal through an owned pipe. The parent kills
only the known child it created after receiving that signal. No arbitrary
external process or real work is interrupted; all fixture roots are cleaned
by the harness. The main CAS interface rejects former crash-hook arguments.

## Actually exercised

Run locally:
```
python -B -m unittest -v test_atomic_fixture
python -B fixture_proof.py
```

11/11 tests pass. Two independent processes start from the same revision,
with separate jobs and leases but identical content SHA. Actual result is
one atomic synthetic commit and one HOLD, revision 1, exactly one content
lease. A killed child before rename leaves revision 0 and no committed
lease; one orphan staging file is cleaned, valid original proposal can
recover. A killed child after rename+directory fsync leaves revision 1
and one lease; resend of the old proposal is rejected. Both final states
canonical and unique, exact SHA measured in evidence.json.

Other tests prove stale/expired sample, wrong revision/forged dispatch flag,
unknown state, linked snapshot and non-fixture root rejection; exact same
reserved job produces no new lease, and the normal commit interface has no
crash-hook parameter. The new test-only instrumentation reproduces the
prior observed canonical outcomes exactly (evidence SHA-256
9586abe599180af6a2debdc0113a053ac9b890a36eb7a00006bfb4e8fdce7a81 in this run).
This is actual test-process termination at observed operation boundaries, not
a production crash simulator or a claim of power-loss durability.

## Adoption HOLD

An actual production coordinator must first identify its one authoritative
ledger, durable transaction/locking semantics, trusted resource sampling
and authenticated manager/worker identities. Adopt the same CAS idea there
only after independent review, not by pointing this synthetic file-backed
class at its existing state. Actual dispatch still requires explicit
authority, exact receipts/handoff scope and lifecycle/release evidence.
The Linux same-filesystem rename/flock/fsync demonstration is not a power-loss
or distributed/network filesystem guarantee, and does not defend against
hostile same-user mutation, fabricated measurements or untrusted OS/runtime.
No throughput, full reel approval or deployment claimed.

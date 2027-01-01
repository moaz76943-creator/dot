"""Original pure resource admission proposal; no job dispatch or ledger I/O (MIT)."""
from __future__ import annotations
import hashlib
import json
import re

RES = ('workers', 'cpu', 'ram_mib', 'disk_mib')
CAP = {'workers': 64, 'cpu': 512, 'ram_mib': 2**24, 'disk_mib': 2**26}
ID = re.compile(r'[A-Za-z0-9][A-Za-z0-9_-]{0,79}\Z')
SHA = re.compile(r'[0-9a-f]{64}\Z')
LIMIT = 128
REQUEST = {'job', 'content_key', 'lease_sha', 'attempt', 'priority', 'resources'}
LEASE = REQUEST - {'priority'} | {'state'}

class Held(ValueError):
    pass


def need(ok, message):
    if not ok:
        raise Held(message)


def fields(value, names):
    need(type(value) is dict and set(value) == set(names), 'exact schema required')


def integer(value, lower, upper):
    need(type(value) is int and lower <= value <= upper, 'invalid bounded integer')
    return value


def token(value, regex):
    need(type(value) is str and regex.fullmatch(value) is not None, 'invalid opaque identifier')
    return value


def vector(value, *, request=False):
    fields(value, RES)
    for k in RES:
        integer(value[k], 1 if request else 0, CAP[k])
    if request:
        need(value['workers'] == 1, 'one dispatch lease per worker')
    return dict(value)


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def rows(value):
    need(type(value) is list and len(value) <= LIMIT, 'bounded rows required')
    return value


def entry(row, *, request):
    fields(row, REQUEST if request else LEASE)
    token(row['job'], ID); token(row['content_key'], SHA); token(row['lease_sha'], SHA)
    integer(row['attempt'], 1, 1000)
    vector(row['resources'], request=True)
    if request:
        integer(row['priority'], 0, 100)
    else:
        need(type(row['state']) is str and row['state'] in ('reserved', 'working', 'release_unknown'), 'invalid active state')
    return row


def validate(snapshot, sample, requests, now_ms):
    fields(snapshot, {'revision','leases'})
    integer(snapshot['revision'], 0,2**53-2)
    for row in rows(snapshot['leases']):
        entry(row, request=False)
    # The authoritative active snapshot must not be internally ambiguous.
    for key in ('job','content_key','lease_sha'):
        need(len({r[key] for r in snapshot['leases']}) == len(snapshot['leases']), 'ambiguous active ledger '+key)
    fields(sample, {'observed_ms','max_age_ms','limit','available','reserve'})
    integer(now_ms,0,2**53-1); integer(sample['observed_ms'],0,2**53-1)
    integer(sample['max_age_ms'],1,5000)
    need(sample['observed_ms']<=now_ms,'future observation')
    for key in ('limit','available','reserve'):
        vector(sample[key])
    for row in rows(requests):
        entry(row, request=True)
    need(len({r['job'] for r in requests}) == len(requests),'duplicate request job')
    need(len({r['lease_sha'] for r in requests}) == len(requests),'duplicate request lease')


def propose(snapshot, sample, requests, *, now_ms):
    """Return a compare-and-swap proposal, NOT persisted leases or launch approval.

    The caller supplies a trusted atomic ledger view, monotonic time, and capacity
    sample. Every active full reservation remains charged even if release time is
    unknown; no expiry/interrupt/reclaim. Available host capacity is conservative:
    active reservations are additionally deducted to cover as-yet-unconsumed peaks.
    """
    validate(snapshot,sample,requests,now_ms)
    by_job={r['job']:r for r in snapshot['leases']}
    by_key={r['content_key']:r for r in snapshot['leases']}
    by_lease={r['lease_sha']:r for r in snapshot['leases']}
    used={k:sum(r['resources'][k] for r in snapshot['leases']) for k in RES}
    budget={k:min(sample['limit'][k],max(0,sample['available'][k]-sample['reserve'][k])) for k in RES}
    fresh=now_ms-sample['observed_ms']<=sample['max_age_ms']
    proposed=[]; decisions=[]
    # Stable priority then opaque ID. No priority preemption of active work.
    for row in sorted(requests,key=lambda r:(-r['priority'],r['job'])):
        job=row['job'];key=row['content_key'];lease=row['lease_sha'];r=by_job.get(job)
        reason=None
        if r is not None:
            same=all(row[k]==r[k] for k in LEASE-{'state'})
            if same:
                reason='CONTINUE_EXISTING' if r['state']!='release_unknown' else 'HOLD_EXISTING_RELEASE_UNKNOWN'
            else:
                reason='HOLD_EXISTING_JOB_CHANGED'
        elif key in by_key:
            reason='WAIT_CONTENT_LEASE'
        elif lease in by_lease:
            reason='HOLD_LEASE_ALREADY_BOUND'
        elif not fresh:
            reason='HOLD_STALE_SAMPLE'
        elif len(snapshot['leases'])+len(proposed)>=LIMIT:
            reason='HOLD_LEDGER_CAPACITY'
        elif any(used[k]+row['resources'][k]>budget[k] for k in RES):
            reason='HOLD_RESOURCE_BUDGET'
        else:
            r={k:row[k] for k in LEASE-{'state'}} | {'state':'reserved'}
            # Preserve caller's immutable identity; make no cache/reuse/QA assertion.
            r['resources']=dict(r['resources']);proposed.append(r)
            by_job[job]=r;by_key[key]=r;by_lease[lease]=r
            used={k:used[k]+r['resources'][k] for k in RES}
            reason='PROPOSE_RESERVATION_CAS_REQUIRED'
        decisions.append({'job':job,'content_key':key,'decision':reason,
                          'dispatch_authorized':False})
    return {'scope':'SYNTHETIC_OR_TRUSTED_MANAGER_DRY_RUN_ONLY','snapshot_sha256':digest(snapshot),
            'sample_sha256':digest(sample),'requests_sha256':digest(requests),'now_ms':now_ms,
            'expected_revision':snapshot['revision'],'resource_budget':budget,
            'resource_reserved_after_proposal':used,'sample_fresh':fresh,
            'decisions':decisions,'proposed_leases':proposed,'persisted':False,
            'dispatch_authorized':False,'release_approved':False,'published':False}


def compare_and_swap(snapshot, sample, requests, proposal, *, now_ms):
    """Pure next-state calculation, must run under external ledger's actual lock.

    Even success does not persist state or authorize work. Recompute the original
    proposal and re-evaluate with current time before proposing atomic ledger write.
    A changed ledger, sample, request, expired measurement or tampered proposal holds.
    The manager must actually commit the exact state under lock before any dispatch.
    """
    need(type(proposal) is dict and 'now_ms' in proposal,'invalid proposal')
    prior_time=integer(proposal['now_ms'],0,2**53-1)
    integer(now_ms,prior_time,2**53-1)
    exact=propose(snapshot,sample,requests,now_ms=prior_time)
    need(exact==proposal and digest(exact)==digest(proposal),'stale or changed proposal')
    current=propose(snapshot,sample,requests,now_ms=now_ms)
    need(current['proposed_leases']==exact['proposed_leases'] and current['sample_fresh'], 'admission expired or changed')
    # New independent value. Caller's authoritative state not mutated.
    new=list(snapshot['leases'])+current['proposed_leases']
    return {'next_snapshot':{'revision':snapshot['revision']+int(bool(current['proposed_leases'])),
                             'leases':json.loads(json.dumps(new))},
            'persisted':False,'dispatch_authorized':False,'approval':'EXTERNAL_ATOMIC_COMMIT_REQUIRED'}

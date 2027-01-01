"""Bounded, standard-library admission overhead microbenchmark; no dispatch."""
import json
import statistics
import time
from admission import compare_and_swap,propose
from test_admission import H, job, lease, R, snapshot


def main():
    # Eight exact duplicate content requests, 72 distinct, two active leases.
    jobs=[job(i,priority=100 if i<8 or i>=72 else 50,key=H(i-72) if i>=72 else None) for i in range(80)]
    active=snapshot(lease(job(100)),lease(job(101),'release_unknown'))
    capacity={'observed_ms':100,'max_age_ms':1000,'limit':R(8,16,900,420),
              'available':R(12,24,1400,800),'reserve':R(0,0,100,100)}
    expected=propose(active,capacity,jobs,now_ms=100)
    assert len(expected['proposed_leases'])==6
    p_times=[];c_times=[]
    count=150
    for _ in range(count):
        t=time.perf_counter_ns();p=propose(active,capacity,jobs,now_ms=100);p_times.append(time.perf_counter_ns()-t)
        t=time.perf_counter_ns();c=compare_and_swap(active,capacity,jobs,p,now_ms=101);c_times.append(time.perf_counter_ns()-t)
        assert p==expected and not c['persisted'] and not c['dispatch_authorized']
    def timing(values):
        return {'median_ms':statistics.median(values)/1e6,'max_ms':max(values)/1e6,
                'p95_ms':sorted(values)[int(.95*(len(values)-1))]/1e6,'total_ms':sum(values)/1e6}
    print(json.dumps({'scope':'SYNTHETIC_ADMISSION_OVERHEAD_ONLY','iterations':count,'requests':len(jobs),
        'unique_content_keys':len({j['content_key'] for j in jobs}), 'active_already_reserved':2,
        'proposed_new_leases':len(expected['proposed_leases']),'new_actual_jobs_dispatched':0,
        'total_used_resources':expected['resource_reserved_after_proposal'],
        'decision_counts':{d:sum(x['decision']==d for x in expected['decisions']) for d in sorted({r['decision'] for r in expected['decisions']})},
        'proposal_timing':timing(p_times),'pure_cas_timing':timing(c_times),
        'actual_render_time_measured':False,'production_throughput_measured':False,
        'limit':'Arithmetic/admission overhead only; no host resource or actual renderer timing.'},indent=2))

if __name__=='__main__':main()

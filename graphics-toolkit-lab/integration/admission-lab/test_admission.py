"""Pure synthetic admission fixtures; no real files, dispatch, leases or hardware."""
import copy
import unittest
from admission import Held, compare_and_swap, digest, propose


def R(workers=1,cpu=2,ram=100,disk=50):
    return {'workers':workers,'cpu':cpu,'ram_mib':ram,'disk_mib':disk}


def H(x):return digest({'fixture':x})


def job(i,*,priority=50,key=None,resources=None):
    return {'job':f'job{i:03}','content_key':H(i) if key is None else key,
            'lease_sha':H(f'lease{i}'),'attempt':1,'priority':priority,
            'resources':R() if resources is None else resources}


def lease(j,state='working'):
    return {k:copy.deepcopy(v) for k,v in j.items() if k!='priority'}|{'state':state}


def sample():
    return {'observed_ms':100,'max_age_ms':1000,'limit':R(4,8,500,250),
            'available':R(8,16,800,500),'reserve':R(0,0,100,100)}


def snapshot(*entries):return {'revision':4,'leases':list(entries)}


class AdmissionTests(unittest.TestCase):
    def run_gate(self,jobs,*,active=(),cap=None,now=100):
        return propose(snapshot(*active),cap or sample(),jobs,now_ms=now)
    def decision(self,result,jobid):
        return next(r['decision'] for r in result['decisions'] if r['job']==jobid)

    def test_worker_cpu_ram_and_disk_caps(self):
        result=self.run_gate([job(i) for i in range(8)])
        self.assertEqual(len(result['proposed_leases']),4)
        self.assertEqual(result['resource_reserved_after_proposal'],R(4,8,400,200))
        for field in ['cpu','ram_mib','disk_mib']:
            cap=sample();cap['limit'][field]=job(0)['resources'][field]
            result=self.run_gate([job(0),job(1)],cap=cap)
            self.assertEqual(len(result['proposed_leases']),1,field)
            self.assertEqual(self.decision(result,'job001'),'HOLD_RESOURCE_BUDGET')
    def test_headroom_and_existing_peak_conservative(self):
        cap=sample();cap['available']['disk_mib']=180;cap['reserve']['disk_mib']=100
        result=self.run_gate([job(1)],cap=cap,active=[lease(job(0))])
        self.assertEqual(result['resource_budget']['disk_mib'],80)
        self.assertEqual(self.decision(result,'job001'),'HOLD_RESOURCE_BUDGET')
        self.assertEqual(result['resource_reserved_after_proposal']['disk_mib'],50)
    def test_existing_different_job_same_content_waits(self):
        j=job(1,key=job(0)['content_key'])
        result=self.run_gate([j,job(0),job(2)],active=[lease(job(0))])
        self.assertEqual(self.decision(result,'job000'),'CONTINUE_EXISTING')
        self.assertEqual(self.decision(result,'job001'),'WAIT_CONTENT_LEASE')
        self.assertEqual([x['job'] for x in result['proposed_leases']],['job002'])
    def test_same_batch_alias_priority_stable_and_never_duplicate(self):
        requests=[job(3,key=job(2)['content_key']),job(2,priority=90),job(1)]
        a=self.run_gate(requests);b=self.run_gate(list(reversed(requests)))
        self.assertEqual(a['decisions'],b['decisions'])
        self.assertEqual(a['proposed_leases'],b['proposed_leases'])
        self.assertEqual(self.decision(a,'job003'),'WAIT_CONTENT_LEASE')
    def test_existing_changed_input_and_unknown_release_hold(self):
        result=self.run_gate([job(0),job(1,key=job(0)['content_key']),job(2)],active=[lease(job(0),'release_unknown')])
        self.assertEqual(self.decision(result,'job000'),'HOLD_EXISTING_RELEASE_UNKNOWN')
        self.assertEqual(self.decision(result,'job001'),'WAIT_CONTENT_LEASE')
        self.assertEqual(self.decision(result,'job002'),'PROPOSE_RESERVATION_CAS_REQUIRED')
        changed=job(0);changed['attempt']=2
        result=self.run_gate([changed],active=[lease(job(0))]);self.assertEqual(self.decision(result,'job000'),'HOLD_EXISTING_JOB_CHANGED')
    def test_stale_capacity_holds_new_but_not_existing(self):
        result=self.run_gate([job(0),job(1)],active=[lease(job(0))],now=1101)
        self.assertFalse(result['sample_fresh']);self.assertEqual(self.decision(result,'job000'),'CONTINUE_EXISTING')
        self.assertEqual(self.decision(result,'job001'),'HOLD_STALE_SAMPLE')
    def test_cas_concurrent_proposal_cannot_reuse_stale_snapshot(self):
        snap=snapshot();cap=sample();jobs=[job(0),job(1)]
        a=propose(snap,cap,jobs,now_ms=100);b=propose(snap,cap,[job(2)],now_ms=100)
        next_state=compare_and_swap(snap,cap,jobs,a,now_ms=101)
        self.assertFalse(next_state['dispatch_authorized'] or next_state['persisted'])
        self.assertEqual(snap,snapshot());self.assertEqual(next_state['next_snapshot']['revision'],5)
        with self.assertRaises(Held):compare_and_swap(next_state['next_snapshot'],cap,[job(2)],b,now_ms=101)
    def test_cas_expired_or_tampered_or_changed_sample(self):
        snap=snapshot();cap=sample();jobs=[job(0)];p=propose(snap,cap,jobs,now_ms=100)
        with self.assertRaises(Held):compare_and_swap(snap,cap,jobs,p,now_ms=1101)
        tampered=copy.deepcopy(p);tampered['dispatch_authorized']=0
        with self.assertRaises(Held):compare_and_swap(snap,cap,jobs,tampered,now_ms=101)
        cap['available']['ram_mib']+=1
        with self.assertRaises(Held):compare_and_swap(snap,cap,jobs,p,now_ms=101)
    def test_no_false_evidence_and_bad_inputs_fail_closed(self):
        result=self.run_gate([job(0)]);self.assertFalse(result['dispatch_authorized'] or result['persisted'] or result['release_approved'] or result['published'])
        self.assertNotIn('output_sha256',str(result))
        bad=job(1);bad['job']='../escape'
        with self.assertRaises(Held):self.run_gate([bad])
        bad=job(1);bad['resources']['cpu']=True
        with self.assertRaises(Held):self.run_gate([bad])
        with self.assertRaises(Held):self.run_gate([job(2)],active=[lease(job(0)),lease(job(1,key=job(0)['content_key']))])
    def test_overcapacity_and_lease_identity_never_interrupts(self):
        cap=sample();cap['limit']['cpu']=1
        active=lease(job(0));alias=job(1);alias['lease_sha']=active['lease_sha']
        result=self.run_gate([alias,job(2)],active=[active],cap=cap)
        self.assertEqual(self.decision(result,'job001'),'HOLD_LEASE_ALREADY_BOUND')
        self.assertEqual(self.decision(result,'job002'),'HOLD_RESOURCE_BUDGET')
        self.assertEqual(result['resource_reserved_after_proposal'],active['resources'])
        self.assertEqual(result['proposed_leases'],[])


if __name__=='__main__':unittest.main()

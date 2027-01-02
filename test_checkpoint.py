import copy,json,os,pathlib,subprocess,sys,tempfile,threading,unittest
from checkpoint import Ledger,checkpoint_plan
from studio import fixture_plan

def profile():return {'schema':'checkpoint-plan-v1','episode':fixture_plan('a'*64,'b'*64),'runtime_sha256':'c'*64,'encoder_sha256':'d'*64}
def jobs():return checkpoint_plan(profile())['jobs']
def receipt(job):return {'decoded_frames':job['identity']['shot']['source_out']-job['identity']['shot']['source_in'],'source_clock_sha256':'e'*64,'decoded_sequence_sha256':'f'*64}

class Tests(unittest.TestCase):
    def fixture(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);return t
    def test_identity_deterministic(self):self.assertEqual(jobs(),jobs());self.assertEqual(len({x['key'] for x in jobs()}),3)
    def test_source_runtime_changes(self):
        a=jobs();p=profile();p['episode']['assets'][0]['source_sha256']='1'*64;b=checkpoint_plan(p)['jobs'];self.assertTrue(all(x['key']!=y['key'] for x,y in zip(a,b)))
        p=profile();p['runtime_sha256']='2'*64;self.assertNotEqual(a,checkpoint_plan(p)['jobs'])
        p=profile();p['encoder_sha256']='3'*64;self.assertNotEqual(a,checkpoint_plan(p)['jobs'])
    def test_timeline_change(self):
        p=profile();p['episode']['chapters'][0]['shots'][0]['id']='changed';self.assertTrue(all(x['key']!=y['key'] for x,y in zip(jobs(),checkpoint_plan(p)['jobs'])))
    def test_middle_failure_restart(self):
        t=self.fixture();a,b,c=jobs()
        with Ledger(t) as ledger:
            for j in (a,c):k=ledger.claim(j)['token'];ledger.commit(j,k,b'finished synthetic bytes',receipt(j))
            token=ledger.claim(b)['token']
            self.assertEqual(ledger.inspect(b)['state'],'CLAIMED_OR_INTERRUPTED_HOLD')
        with Ledger(t) as ledger:
            self.assertEqual(ledger.inspect(a)['state'],'REUSABLE_BYTE_IDENTITY_ONLY');self.assertEqual(ledger.inspect(c)['state'],'REUSABLE_BYTE_IDENTITY_ONLY');self.assertEqual(ledger.claim(b)['state'],'CLAIM_CONFLICT_HOLD')
            with self.assertRaises(ValueError):ledger.acknowledge_stopped(b,token)
            ledger.acknowledge_stopped(b,token,owner_confirmed_stopped=True);k=ledger.claim(b)['token'];self.assertNotEqual(k,token);ledger.commit(b,k,b'repaired synthetic bytes',receipt(b));self.assertEqual(ledger.inspect(b)['state'],'REUSABLE_BYTE_IDENTITY_ONLY')
    def test_concurrent_claim(self):
        t=self.fixture();j=jobs()[0];barrier=threading.Barrier(2);out=[]
        def worker():
            with Ledger(t) as l:barrier.wait();out.append(l.claim(j)['state'])
        a=threading.Thread(target=worker);b=threading.Thread(target=worker);a.start();b.start();a.join(5);b.join(5);self.assertEqual(sorted(out),['CLAIMED','CLAIM_CONFLICT_HOLD'])
    def test_completed_during_claim_race(self):
        import checkpoint
        from unittest.mock import patch
        t=self.fixture();j=jobs()[0]
        with Ledger(t) as first, Ledger(t) as second:
            token=first.claim(j)['token'];original=checkpoint._write
            def interleave(fd,name,data):
                if name=='claim.json':first.commit(j,token,b'completed during race',receipt(j))
                return original(fd,name,data)
            with patch.object(checkpoint,'_write',side_effect=interleave):self.assertEqual(second.claim(j)['state'],'REUSABLE_BYTE_IDENTITY_ONLY')
            self.assertFalse((pathlib.Path(t.name)/j['key']/'claim.json').exists())
    def test_corrupt_artifact(self):
        t=self.fixture();j=jobs()[0]
        with Ledger(t) as l:k=l.claim(j)['token'];l.commit(j,k,b'good',receipt(j));(pathlib.Path(t.name)/j['key']/'done'/'artifact.bin').write_bytes(b'bad');self.assertEqual(l.inspect(j)['state'],'HOLD_INVALID')
    def test_corrupt_receipt(self):
        t=self.fixture();j=jobs()[0]
        with Ledger(t) as l:k=l.claim(j)['token'];l.commit(j,k,b'good',receipt(j));(pathlib.Path(t.name)/j['key']/'done'/'receipt.json').write_text('{}');self.assertEqual(l.inspect(j)['state'],'HOLD_INVALID')
    def test_changed_identity_not_reused(self):
        t=self.fixture();j=jobs()[0]
        with Ledger(t) as l:
            k=l.claim(j)['token'];l.commit(j,k,b'good',receipt(j));p=profile();p['runtime_sha256']='8'*64;self.assertEqual(l.inspect(checkpoint_plan(p)['jobs'][0])['state'],'MISSING')
    def test_stale_partial_never_reused(self):
        t=self.fixture();j=jobs()[0]
        with Ledger(t) as l:
            token=l.claim(j)['token'];pending=pathlib.Path(t.name)/j['key']/('pending-'+token);pending.mkdir();(pending/'artifact.bin').write_bytes(b'partial');self.assertEqual(l.inspect(j)['state'],'CLAIMED_OR_INTERRUPTED_HOLD');l.acknowledge_stopped(j,token,owner_confirmed_stopped=True);self.assertTrue((pathlib.Path(t.name)/j['key']/('abandoned-'+token)/'artifact.bin').is_file());self.assertEqual(l.claim(j)['state'],'CLAIMED')
    def test_wrong_owner(self):
        t=self.fixture();j=jobs()[0]
        with Ledger(t) as l:l.claim(j);self.assertRaises(ValueError,l.commit,j,'a'*32,b'bad',receipt(j))
    def test_path_traversal(self):
        t=self.fixture();j=copy.deepcopy(jobs()[0]);j['key']='../outside'
        with Ledger(t) as l:self.assertEqual(l.inspect(j)['state'],'HOLD_INVALID');self.assertRaises(ValueError,l.claim,j)
    def test_symlink(self):
        t=self.fixture();j=jobs()[0];other=self.fixture();(pathlib.Path(t.name)/j['key']).symlink_to(other.name,target_is_directory=True)
        with Ledger(t) as l:self.assertEqual(l.inspect(j)['state'],'HOLD_INVALID');self.assertRaises(OSError,l.claim,j)
    def test_artifact_symlink(self):
        t=self.fixture();j=jobs()[0];other=self.fixture();target=pathlib.Path(other.name)/'data';target.write_bytes(b'good')
        with Ledger(t) as l:
            k=l.claim(j)['token'];l.commit(j,k,b'good',receipt(j));f=pathlib.Path(t.name)/j['key']/'done'/'artifact.bin';f.unlink();f.symlink_to(target);self.assertEqual(l.inspect(j)['state'],'HOLD_INVALID');self.assertEqual(target.read_bytes(),b'good')
    def test_plain_path_denied(self):
        t=self.fixture();self.assertRaises(ValueError,Ledger,t.name)
    def test_wrong_decoded_count(self):
        t=self.fixture();j=jobs()[0]
        with Ledger(t) as l:
            k=l.claim(j)['token'];r=receipt(j);r['decoded_frames']-=1;self.assertRaises(ValueError,l.commit,j,k,b'bad',r)
    def test_cli_checkpoint_plan(self):
        p=subprocess.run([sys.executable,'-B',str(pathlib.Path(__file__).with_name('studio.py')),'checkpoint-plan'],input=json.dumps(profile()).encode(),stdout=subprocess.PIPE,check=True);r=json.loads(p.stdout);self.assertEqual(len(r['jobs']),3);self.assertFalse(r['source_runtime_verified'])

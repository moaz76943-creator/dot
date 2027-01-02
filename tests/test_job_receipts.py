import copy,contextlib,io,json,os,subprocess,sys,tempfile,time,unittest
from unittest.mock import patch
from pathlib import Path
import job_receipts as jr
import studio

class Tests(unittest.TestCase):
 def prepare(self,root):
    job=root/'job001';job.mkdir();stage=job/'render-input';stage.mkdir();(stage/'index.html').write_text('original test data')
    (job/'raw.mp4').write_bytes(b'synthetic artifact bytes, not actual video')
    (job/'render.log').write_text('synthetic log')
    (job/'qa.log').write_text('synthetic hold')
    qa={'pass':False,'reason':'synthetic HOLD'};(job/'visual-qa.json').write_text(json.dumps(qa))
    fp={'inputs':{'frames':60,'size':[540,960],'fps':30,'recipe_sha256':'a'*64},'deps':{'qualified':True,'sha256':'e'*64},'runtime':{'chromium':'b'*64}}
    identity=jr.tree_identity(stage)
    (job/'input-receipt.json').write_text(json.dumps({'schema':jr.SCHEMA,'status':'IN_PROGRESS','fingerprint':fp,
                      'fingerprint_sha256':jr.hash_object(fp),'render_input':identity,'publish':False}))
    result={'status':'REVIEW_ONLY_HOLD','raw_verified':True,'raw_sha256':jr.digest(job/'raw.mp4'),'raw_bytes':(job/'raw.mp4').stat().st_size,
            'frames':60,'size':[540,960],'fps':30,'silent':True,'qa':qa,'qa_exit':1,'release_ready':False,'publish':False}
    receipt=jr.seal(job,result,fp,identity)
    return job,fp,identity,receipt
 def test_exact_reuse_and_original_unchanged(self):
    with tempfile.TemporaryDirectory() as d:
     job,fp,stage,r=self.prepare(Path(d));before=jr.tree_identity(job)
     result=jr.recover(job,r,fp,stage)
     self.assertTrue(result['reused']);self.assertFalse(result['release_ready']);self.assertFalse(result['qa']['pass'])
     self.assertEqual(jr.tree_identity(job),before)
 def test_cli_recover_entrypoint_no_renderer(self):
    with tempfile.TemporaryDirectory() as d:
     root=Path(d);jobs=root/'jobs';jobs.mkdir();job,fp,stage,r=self.prepare(jobs)
     (job/'receipt.json').write_text(json.dumps(r))
     before=jr.tree_identity(job)
     with patch.object(studio,'STUDIO',root),patch.object(studio,'doctor',return_value={'visual_preflight_ready':True}),patch.object(studio,'fingerprint',return_value=fp),patch.object(studio,'run_visual',side_effect=AssertionError('renderer called')),patch.object(sys,'argv',['studio.py','recover','--job','job001']),contextlib.redirect_stdout(io.StringIO()) as out:
      self.assertEqual(studio.main(),0);self.assertEqual(json.loads(out.getvalue())['status'],'CACHED_REVIEW_ONLY_HOLD')
     self.assertEqual(jr.tree_identity(job),before)
 def test_environment_does_not_expand_secret(self):
    with patch.dict(os.environ,{'EXAMPLE_SECRET_TOKEN':'not-a-real-secret','LD_PRELOAD':'bad'},clear=False):
     self.assertNotIn('EXAMPLE_SECRET_TOKEN',studio.local_env())
     self.assertNotIn('LD_PRELOAD',studio.local_env())
     self.assertNotIn('EXAMPLE_SECRET_TOKEN',studio.env_for(type('Args',(),{'deps':None})()))
 def test_reject_wrong_plan_runtime_and_dependency_identity(self):
    with tempfile.TemporaryDirectory() as d:
     job,fp,stage,r=self.prepare(Path(d))
     for k,v in [('inputs',{'changed':True}),('runtime',{'chromium':'x'}),('deps',{'qualified':False})]:
      f=copy.deepcopy(fp);f[k]=v
      with self.assertRaises(ValueError):jr.recover(job,r,f,stage)
 def test_wrong_artifact_input_stage_partial(self):
    for target in ['raw.mp4','render.log','visual-qa.json','input-receipt.json','render-input/index.html']:
     with tempfile.TemporaryDirectory() as d:
      job,fp,stage,r=self.prepare(Path(d));(job/target).write_text('changed')
      with self.assertRaises(ValueError):jr.recover(job,r,fp,jr.tree_identity(job/'render-input'))
    with tempfile.TemporaryDirectory() as d:
     job,fp,stage,r=self.prepare(Path(d));(job/'qa.log').unlink()
     with self.assertRaises(ValueError):jr.recover(job,r,fp,stage)
 def test_legacy_receipt_holds(self):
    with tempfile.TemporaryDirectory() as d:
     job,fp,stage,r=self.prepare(Path(d));r.pop('schema')
     with self.assertRaisesRegex(ValueError,'LEGACY'):jr.recover(job,r,fp,stage)
 def test_forged_qa_result_or_frames(self):
    with tempfile.TemporaryDirectory() as d:
     job,fp,stage,r=self.prepare(Path(d))
     for k,v in [('qa',{'pass':True}),('frames',59),('release_ready',True),('fingerprint_sha256','f'*64)]:
      x=copy.deepcopy(r);x[k]=v
      with self.assertRaises(ValueError):jr.recover(job,x,fp,stage)
 def test_lane_independent_process_contention(self):
    with tempfile.TemporaryDirectory() as d:
     path=Path(d)
     cmd=[sys.executable,'-c','import sys,job_receipts as j; from pathlib import Path;\ntry:\n with j.lane(Path(sys.argv[1])): print("unexpected")\nexcept ValueError as e: print(str(e));sys.exit(2)',d]
     with jr.lane(path):
      p=subprocess.run(cmd,cwd=studio.ROOT,capture_output=True,text=True,env={'PATH':os.environ['PATH'],'PYTHONDONTWRITEBYTECODE':'1'})
      self.assertEqual(p.returncode,2);self.assertIn('RENDER_LANE_BUSY_HOLD',p.stdout)
     with jr.lane(path):pass
 def test_marker_survives_failure_and_blocks_new_job(self):
    with tempfile.TemporaryDirectory() as d:
     path=Path(d)
     with jr.lane(path) as marker:jr.start_marker(marker,'jobA')
     with self.assertRaisesRegex(ValueError,'STALE_OR_ACTIVE'): 
      with jr.lane(path):pass
 def test_marker_clears_only_matching_completed_identity(self):
    with tempfile.TemporaryDirectory() as d:
     path=Path(d)
     with jr.lane(path) as marker:
      jr.start_marker(marker,'jobA')
      with self.assertRaises(ValueError):jr.complete_marker(marker,'jobB')
      jr.complete_marker(marker,'jobA')
     with jr.lane(path):pass
 def test_symlink_tree_and_lock_rejected(self):
    with tempfile.TemporaryDirectory() as d:
     path=Path(d);(path/'target').write_text('x');(path/'alias').symlink_to(path/'target')
     with self.assertRaises(ValueError):jr.tree_identity(path)
     (path/'.render-lane.lock').symlink_to(path/'target')
     with self.assertRaises(OSError):
      with jr.lane(path):pass
 def test_known_prelaunch_failed_job_does_not_block_next(self):
    with tempfile.TemporaryDirectory() as d:
     root=Path(d);jobs=root/'jobs';jobs.mkdir()
     with patch.object(studio,'STUDIO',root),patch.object(studio,'doctor',return_value={'visual_preflight_ready':True}),patch.object(studio,'fingerprint',return_value={'inputs':{}}),patch.object(studio,'stage_demo',side_effect=ValueError('bad staged input before launch')),patch.object(sys,'argv',['studio.py','demo','--job','prelaunch']):
      with self.assertRaisesRegex(ValueError,'before launch'):studio.main()
     r=json.loads((jobs/'prelaunch'/'receipt.json').read_text());self.assertTrue(r['lane_idle_proven']);self.assertEqual(r['status'],'HOLD')
     self.assertFalse((jobs/'.render-lane.active').exists())
     with jr.lane(jobs):pass
 def test_known_nonzero_exit_without_descendants_releases(self):
    with tempfile.TemporaryDirectory() as d:
     root=Path(d);w=jr.ProcessWitness()
     code,_=studio.command([sys.executable,'-c','import sys;sys.exit(7)'],root/'exit.log',studio.local_env(),w,timeout=2)
     self.assertEqual(code,7);self.assertTrue(w.safe_to_release)
 def test_cli_completed_failure_preserves_receipt_then_new_lane(self):
    with tempfile.TemporaryDirectory() as d:
     root=Path(d);jobs=root/'jobs';jobs.mkdir();stage=jobs
     def failed(args,job,stage,witness,full,expected):
      code,_=studio.command([sys.executable,'-c','import sys;sys.exit(9)'],job/'render.log',studio.local_env(),witness,timeout=2)
      self.assertEqual(code,9);raise ValueError('synthetic completed render exit')
     with patch.object(studio,'STUDIO',root),patch.object(studio,'doctor',return_value={'visual_preflight_ready':True}),patch.object(studio,'fingerprint',return_value={'inputs':{}}),patch.object(studio,'stage_demo',return_value=stage),patch.object(studio,'run_visual',side_effect=failed),patch.object(sys,'argv',['studio.py','demo','--job','finishedfail']):
      with self.assertRaisesRegex(ValueError,'completed render'):studio.main()
     self.assertTrue(json.loads((jobs/'finishedfail'/'receipt.json').read_text())['lane_idle_proven'])
     with jr.lane(jobs):pass
 def test_cli_unknown_failure_preserves_lane_marker(self):
    with tempfile.TemporaryDirectory() as d:
     root=Path(d);jobs=root/'jobs';jobs.mkdir()
     def unknown(args,job,stage,witness,full,expected):
      witness.safe_to_release=False;raise ValueError('synthetic unknown child')
     with patch.object(studio,'STUDIO',root),patch.object(studio,'doctor',return_value={'visual_preflight_ready':True}),patch.object(studio,'fingerprint',return_value={'inputs':{}}),patch.object(studio,'stage_demo',return_value=jobs),patch.object(studio,'run_visual',side_effect=unknown),patch.object(sys,'argv',['studio.py','demo','--job','unknownfail']):
      with self.assertRaisesRegex(ValueError,'unknown child'):studio.main()
     self.assertFalse(json.loads((jobs/'unknownfail'/'receipt.json').read_text())['lane_idle_proven'])
     with self.assertRaisesRegex(ValueError,'STALE_OR_ACTIVE'):
      with jr.lane(jobs):pass
 def test_detached_child_remains_uncertain(self):
    with tempfile.TemporaryDirectory() as d:
     root=Path(d);w=jr.ProcessWitness()
     # Simulates the actual renderer's detached Chromium process group without launching a renderer.
     cmd=[sys.executable,'-c','import subprocess,sys;subprocess.Popen([sys.executable,"-c","import time;time.sleep(0.4)"],start_new_session=True)']
     with self.assertRaisesRegex(ValueError,'descendant remains'):studio.command(cmd,root/'detached.log',studio.local_env(),w,timeout=2)
     self.assertFalse(w.safe_to_release)
     # Reap only our bounded synthetic child, never clear the uncertainty marker.
     limit=time.monotonic()+2
     while not w._idle() and time.monotonic()<limit:time.sleep(.05)
     self.assertTrue(w._idle());self.assertFalse(w.safe_to_release)
 def test_timeout_does_not_assert_idle(self):
    with tempfile.TemporaryDirectory() as d:
     w=jr.ProcessWitness()
     with self.assertRaises(subprocess.TimeoutExpired):studio.command([sys.executable,'-c','import time;time.sleep(.3)'],Path(d)/'timeout.log',studio.local_env(),w,timeout=.02)
     self.assertFalse(w.safe_to_release)
 def test_status_no_runtime_and_active_marker(self):
    with tempfile.TemporaryDirectory() as d:
     root=Path(d);jobs=root/'jobs';jobs.mkdir()
     with patch.object(studio,'STUDIO',root),patch.object(studio,'doctor',side_effect=AssertionError('doctor called')),patch.object(sys,'argv',['studio.py','status']),contextlib.redirect_stdout(io.StringIO()) as out:
      self.assertEqual(studio.main(),0);self.assertEqual(json.loads(out.getvalue())['status'],'IDLE_SNAPSHOT')
     self.assertEqual(list(jobs.iterdir()),[])
     with jr.lane(jobs) as marker:
      jr.start_marker(marker,'running');self.assertEqual(jr.lane_status(jobs)['status'],'ACTIVE_LOCK_HOLD')
     self.assertEqual(jr.lane_status(jobs)['status'],'UNCERTAIN_MARKER_HOLD')
     self.assertTrue(marker.exists())
 def test_dependency_fingerprint_detects_mutation(self):
    with tempfile.TemporaryDirectory() as d:
     root=Path(d)
     for n in ('numpy','scipy','numpy-1.dist-info','scipy-1.dist-info'):
      (root/n).mkdir();(root/n/'witness').write_text(n)
     a=jr.dependency_identity(root);self.assertTrue(a['qualified'])
     (root/'numpy'/'witness').write_text('new');self.assertNotEqual(a,jr.dependency_identity(root))
if __name__=='__main__':unittest.main()

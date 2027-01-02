import unittest,tempfile,json,os,copy
from pathlib import Path
from segment_checkpoint import Plan,Store,CheckpointError,canonical
from local_probe import normalized
A='a'*64;B='b'*64;C='c'*64;D='d'*64
def plan(**kw):return Plan(**{**dict(total_frames=7,segment_frames=4,source_closure_sha256=A,runtime_lock_sha256=B,encode_settings_sha256=C,width=64,height=64),**kw})
def clock(p,r):return dict(schema='source-clock-v1',source_closure_sha256=p.source_closure_sha256,runtime_lock_sha256=p.runtime_lock_sha256,frames=[dict(absolute_frame=i,time_num=i,time_den=30,captured_frame_sha256=D) for i in range(*r)])
def probe(p,r):
    n=r[1]-r[0];step=p.time_base_den//30
    return dict(codec='h264',pix_fmt='yuv420p',width=p.width,height=p.height,fps=30,time_base_den=p.time_base_den,stream_count=1,audio_stream_count=0,start_pts=0,duration_ts=n*step,decoded_pts=list(range(0,n*step,step)),first_keyframe=True,extradata_sha256=D)
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.p=plan();self.r=(0,4);self.record=probe(self.p,self.r)
        self.store=Store(self.root,self.p,lambda _:copy.deepcopy(self.record))
    def tearDown(self):self.tmp.cleanup()
    def stage(self):
        s=self.store.create_stage(self.r);(s/'media.mp4').write_bytes(b'fake fixture media; probe is mocked');return s
    def commit(self):return self.store.commit(self.r,self.stage(),clock(self.p,self.r))
    def test_ranges(self):
        self.assertEqual(self.p.ranges(),((0,4),(4,7)));self.assertEqual(plan(total_frames=241,segment_frames=120).ranges(),((0,120),(120,240),(240,241)))
        for invalid in (121,0,True,4.0):
            with self.assertRaises(CheckpointError):plan(segment_frames=invalid)
        with self.assertRaises(CheckpointError):plan(fps=29.97)
        with self.assertRaises(CheckpointError):self.store.create_stage((0,3))
    def test_commit_reuse_and_other_missing(self):
        f=self.commit();self.assertTrue(f.is_dir());self.assertTrue(self.store.inspect(self.r)['reuse'])
        self.assertEqual(self.store.inspect((4,7))['status'],'MISSING')
        with self.assertRaises(CheckpointError):self.store.create_stage(self.r)
    def test_interrupted_stage_not_reusable(self):
        s=self.stage();self.assertEqual(self.store.inspect(self.r)['status'],'MISSING');self.assertTrue(s.exists())
    def test_truncated_file_or_probe_failure(self):
        s=self.stage();self.record['decoded_pts'].pop()
        with self.assertRaises(CheckpointError):self.store.commit(self.r,s,clock(self.p,self.r))
        self.assertFalse(self.store.inspect(self.r)['reuse']);self.assertTrue(s.exists())
    def test_wrong_clock_range_runtime(self):
        s=self.stage();c=clock(self.p,self.r);c['frames'][0]['time_num']=1
        with self.assertRaises(CheckpointError):self.store.commit(self.r,s,c)
        c=clock(self.p,self.r);c['runtime_lock_sha256']=D
        with self.assertRaises(CheckpointError):self.store.commit(self.r,s,c)
    def test_different_exact_plan_missing(self):
        f=self.commit()
        for p in (plan(source_closure_sha256=D),plan(runtime_lock_sha256=D),plan(encode_settings_sha256=D),plan(segment_frames=3)):
            self.assertEqual(Store(self.root,p,lambda _:self.record).inspect(p.ranges()[0])['status'],'MISSING')
        self.assertTrue(f.exists())
    def test_media_tamper_preserved(self):
        f=self.commit();(f/'media.mp4').write_bytes(b'changed')
        self.assertEqual(self.store.inspect(self.r)['status'],'HOLD_INVALID_COMMITTED_SEGMENT');self.assertEqual((f/'media.mp4').read_bytes(),b'changed')
        with self.assertRaises(CheckpointError):self.store.create_stage(self.r)
    def test_tampered_media_refused_before_probe(self):
        f=self.commit();(f/'media.mp4').write_bytes(b'new unexpected bytes')
        calls=[]
        store=Store(self.root,self.p,lambda _:calls.append('called'))
        self.assertFalse(store.inspect(self.r)['reuse']);self.assertEqual(calls,[])
    def test_receipt_tamper_source_clock(self):
        f=self.commit();d=json.loads((f/'receipt.json').read_bytes());d['source_clock']['frames'][0]['captured_frame_sha256']=A
        (f/'receipt.json').write_bytes(canonical(d));self.assertFalse(self.store.inspect(self.r)['reuse'])
    def test_wrong_pts_codec_and_audio(self):
        for key,value in [('decoded_pts',[0,512,512,1536]),('codec','hevc'),('audio_stream_count',1),('duration_ts',0),('first_keyframe',False)]:
            s=self.stage();orig=self.record.copy();self.record[key]=value
            with self.assertRaises(CheckpointError):self.store.commit(self.r,s,clock(self.p,self.r))
            self.record=orig
    def test_symlink_or_hardlink_media_rejected(self):
        s=self.stage();target=self.root/'outside.mp4';target.write_bytes(b'fixture');(s/'media.mp4').unlink();(s/'media.mp4').symlink_to(target)
        with self.assertRaises(CheckpointError):self.store.commit(self.r,s,clock(self.p,self.r))
        (s/'media.mp4').unlink();os.link(target,s/'media.mp4')
        with self.assertRaises(CheckpointError):self.store.commit(self.r,s,clock(self.p,self.r))
    def test_interrupted_final_dir_invalid(self):
        f=self.store.final_path(self.r);f.mkdir();(f/'media.mp4').write_bytes(b'partial')
        self.assertEqual(self.store.inspect(self.r)['status'],'HOLD_INVALID_COMMITTED_SEGMENT')
        self.assertTrue(f.exists())
    def test_resume_probe_drift(self):
        self.commit();self.record['extradata_sha256']=A;self.assertFalse(self.store.inspect(self.r)['reuse'])
    def test_probe_normalization(self):
        s=dict(codec_type='video',codec_name='h264',pix_fmt='yuv420p',width=64,height=64,avg_frame_rate='30/1',r_frame_rate='30/1',time_base='1/15360',start_pts=0,duration_ts=2048,nb_frames='4',extradata_hash='SHA256:'+D)
        frames=[dict(media_type='video',pts=i*512,best_effort_timestamp=i*512,duration=512,key_frame=int(i==0)) for i in range(4)]
        q={'streams':[s],'frames':frames};self.assertEqual(normalized(json.dumps(q)),self.record)
        q['frames'][2]['pts']=1
        with self.assertRaises(CheckpointError):normalized(json.dumps(q))
if __name__=='__main__':unittest.main()

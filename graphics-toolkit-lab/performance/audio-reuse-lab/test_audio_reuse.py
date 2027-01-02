"""Synthetic packet/clock tests only — never invoke real media tools or source."""
import copy
import unittest
from pathlib import Path
import tempfile
from unittest.mock import patch
from audio_reuse import Held, compare, parse_probe, compact, sha, _run, _command, _open_exact, _PinnedInput, _safe_copy_path, SOURCE_SHA, SOURCE_BYTES, MOV_ONLY


def h(x):return 'SHA256:'+sha(x.encode())
def fixture():
    return {'format':{'format_name':'mov,mp4,m4a'},'streams':[{'index':1,'codec_type':'audio','codec_name':'aac','codec_tag_string':'mp4a','profile':'LC','sample_fmt':'fltp','sample_rate':'48000','channels':1,'channel_layout':'mono','time_base':'1/48000','extradata_size':5,'extradata_hash':h('extra'),'start_pts':0,'duration_ts':2048,'nb_frames':'3'}],
            'packets':[{'codec_type':'audio','stream_index':1,'pts':p,'dts':p,'duration':1024,'size':'80','flags':'K_','data_hash':h(str(p))} for p in [-1024,0,1024]]}

def with_skip(raw):
    raw['packets'][0]['side_data_list']=[{'side_data_type':'Skip Samples','skip_samples':1024,'discard_padding':0,'skip_reason':0,'discard_reason':0}];return raw

def pcm():return {'format':'f32le','sample_rate':48000,'channels':1,'samples_per_channel':2048,'bytes':8192,'sha256':sha(b'fixture')}

class TestAudioReuse(unittest.TestCase):
    def setUp(self):self.raw=with_skip(fixture());self.a=parse_probe(self.raw)
    def test_exact_identity(self):
        r=compare(self.a,copy.deepcopy(self.a),pcm(),pcm());self.assertEqual(r['status'],'PASS_OBSERVED_AUDIO_IDENTITY');self.assertFalse(r['production_ready'] or r['publish'])
        c=compact(self.a);self.assertEqual(c['count'],3);self.assertEqual(c['packet_start_pts'],-1024);self.assertEqual(c['stream_start_pts'],0);self.assertEqual(c['skip_entries'][0]['skip_samples'],1024)
    def test_packet_hash_and_size_mismatch(self):
        b=copy.deepcopy(self.a);b['packets'][1]['sha256']=sha(b'x');self.assertFalse(compare(self.a,b,pcm(),pcm())['checks']['packet_inventory_and_payloads'])
        b=copy.deepcopy(self.a);b['packets'][0]['size']+=1;self.assertFalse(compare(self.a,b,pcm(),pcm())['checks']['packet_inventory_and_payloads'])
    def test_absolute_clock_mismatch(self):
        b=copy.deepcopy(self.a);b['packets'][1]['pts']+=1;b['stream_start_pts']+=1;r=compare(self.a,b,pcm(),pcm());self.assertFalse(r['checks']['absolute_packet_pts_dts_duration']);self.assertFalse(r['checks']['absolute_stream_clock'])
    def test_codec_extradata_and_padding_mismatch(self):
        b=copy.deepcopy(self.a);b['signature']['extradata_hash']=sha(b'changed');b['stream_padding']['initial_padding']=0;r=compare(self.a,b,pcm(),pcm());self.assertFalse(r['checks']['codec_and_extradata']);self.assertFalse(r['checks']['stream_padding_fields'])
    def test_skip_discard_mismatch(self):
        b=copy.deepcopy(self.a);b['packets'][0]['skip'][0]=0;b['packets'][-1]['skip']=[0,123,0,0];self.assertFalse(compare(self.a,b,pcm(),pcm())['checks']['packet_flags_and_skip_discard'])
    def test_missing_or_different_pcm_remains_hold(self):
        self.assertIsNone(compare(self.a,self.a)['checks']['decoded_pcm_exact']);self.assertNotEqual(compare(self.a,self.a)['status'],'PASS_OBSERVED_AUDIO_IDENTITY')
        b=pcm();b['samples_per_channel']-=1;self.assertFalse(compare(self.a,self.a,pcm(),b)['checks']['decoded_pcm_exact'])
    def test_bad_packet_gap_and_unsupported_container(self):
        raw=copy.deepcopy(self.raw);raw['packets'][1]['dts']=2
        with self.assertRaises(Held):parse_probe(raw)
        raw=copy.deepcopy(self.raw);raw['format']['format_name']='aac'
        with self.assertRaises(Held):parse_probe(raw)
    def test_bad_side_data_missing_hash_and_extra_audio(self):
        raw=copy.deepcopy(self.raw);raw['packets'][0]['side_data_list'][0]['side_data_type']='Unknown'
        with self.assertRaises(Held):parse_probe(raw)
        raw=copy.deepcopy(self.raw);del raw['packets'][0]['data_hash']
        with self.assertRaises(Held):parse_probe(raw)
        raw=copy.deepcopy(self.raw);raw['streams'].append(raw['streams'][0])
        with self.assertRaises(Held):parse_probe(raw)
    def test_gap_and_missing_start_end_fail_closed(self):
        raw=copy.deepcopy(self.raw);raw['packets'][1]['pts']=raw['packets'][1]['dts']=20
        with self.assertRaises(Held):parse_probe(raw)
        raw=copy.deepcopy(self.raw);raw['streams'][0]['duration_ts']=5000
        with self.assertRaises(Held):parse_probe(raw)
    def test_fixed_enum_and_no_arbitrary_args(self):
        with patch('audio_reuse.subprocess.run') as child:
            for op in ('concat','http://example.invalid','ffmpeg',None):
                with self.assertRaises(Held):_run(op,None)
            with self.assertRaises(Held):_run('probe',None)
            child.assert_not_called()

    def test_owned_copy_path_and_fixed_vectors(self):
        with tempfile.TemporaryDirectory(prefix='dot-audio-copy-',dir='/tmp') as temp:
            p=Path(temp)/'copy.m4a';self.assertEqual(_safe_copy_path(p,exists=False),p)
            p.write_bytes(b'synthetic fixture only')
            with self.assertRaises(Held):_safe_copy_path(p,exists=False)
            with _open_exact(p,sha(p.read_bytes()),p.stat().st_size,role='copy') as f:
                tool,args,limit=_command('probe',f)
                self.assertEqual(tool,'/usr/bin/ffprobe');self.assertEqual(args[2:2+len(MOV_ONLY)],MOV_ONLY)
                self.assertEqual(args[-1],f'/proc/self/fd/{f.handle.fileno()}')
                tool,args,limit=_command('pcm',f)
                self.assertEqual(tool,'/usr/bin/ffmpeg');self.assertEqual(args[-3:],['-f','f32le','-'])
                with self.assertRaises(Held):_command('probe',f,p)
                with self.assertRaises(Held):_command('copy',f,p)
                # A forged original capability with synthetic bytes must fail BEFORE child execution.
                fake=_PinnedInput(p,f.handle,'original',SOURCE_SHA,SOURCE_BYTES)
                with tempfile.TemporaryDirectory(prefix='dot-audio-copy-',dir='/tmp') as dest:
                    output=Path(dest)/'copy.m4a';tool,args,limit=_command('copy',fake,output)
                    self.assertEqual(tool,'/usr/bin/ffmpeg');self.assertIn('-copyts',args);self.assertEqual(args[args.index('-c:a')+1],'copy')
                    self.assertEqual(args[-1],str(output));self.assertIn('-ignore_editlist',args)
                    with patch('audio_reuse.subprocess.run') as child:
                        with self.assertRaises(Held):_run('copy',fake,output=output)
                        child.assert_not_called()

    def test_bad_path_link_and_original_pin_refused(self):
        with tempfile.TemporaryDirectory(prefix='dot-audio-copy-',dir='/tmp') as temp:
            p=Path(temp)/'copy.m4a';target=Path(temp)/'fixture.bin';target.write_bytes(b'x');p.symlink_to(target)
            with self.assertRaises(Held):_safe_copy_path(p,exists=True)
            with self.assertRaises(Held):_safe_copy_path(p,exists=False)
            with self.assertRaises(Held):
                with _open_exact(p,sha(b'x'),1,role='copy'):pass
            p.unlink();p.write_bytes(b'x')
            with self.assertRaises(Held):
                with _open_exact(p,sha(b'x'),1):pass
            with self.assertRaises(Held):_safe_copy_path(Path(temp)/'elsewhere.m4a',exists=False)

if __name__=='__main__':unittest.main()

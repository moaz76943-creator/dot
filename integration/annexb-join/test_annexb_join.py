import copy,hashlib,unittest
from annexb_join import plan_join,verify_join,narrow_pair,parse_avcc,JoinError
def ue(v):
    b=bin(v+1)[2:];return '0'*(len(b)-1)+b
def nal(h,bits):
    bits+='1';bits+='0'*((-len(bits))%8)
    rb=bytes(int(bits[i:i+8],2) for i in range(0,len(bits),8));out=bytearray([h]);z=0
    for x in rb:
        if z>=2 and x<=3:out.append(3);z=0
        out.append(x);z=z+1 if x==0 else 0
    return bytes(out)
def config(l0=2,l1=0,sps_tag=0,weighted=0,pid=0,seq=0,groups=0):
    # Deliberately synthetic parameter payload prefix; not a decodable H264 clip.
    sps=nal(0x67,f'{100:08b}{0:08b}{31:08b}'+ue(0)+ue(sps_tag)+'1')
    pps=nal(0x68,ue(pid)+ue(seq)+'10'+ue(groups)+ue(l0)+ue(l1)+str(weighted)+'00'+ue(0)*3+'100')
    return bytes([1,100,0,31,255,225])+len(sps).to_bytes(2,'big')+sps+bytes([1])+len(pps).to_bytes(2,'big')+pps+bytes([253,248,248,0])
def sig():
    return dict(codec_name='h264',codec_type='video',codec_tag='avc1',profile='High',level=31,pix_fmt='yuv420p',width=540,height=960,r_frame_rate='30/1',avg_frame_rate='30/1',time_base_den=15360,sample_aspect_ratio=None,field_order='progressive',has_b_frames=2,color_range=None,color_space=None,color_transfer=None,color_primaries=None,chroma_location='left')
def rec(avcc,labels):
    md5=[hashlib.md5(l.encode()).hexdigest() for l in labels]
    return dict(signature=sig(),avcc=avcc,extradata_sha256=hashlib.sha256(avcc).hexdigest(),media_sha256='a'*64,
                stream_count=1,audio_stream_count=0,duration_ts=len(md5)*512,decoded_pts=[i*512 for i in range(len(md5))],decoded_md5=md5,decoder_exit_code=0,decoder_warnings=[])
class Tests(unittest.TestCase):
    def setUp(self):
        self.a=rec(config(),['A','B']);self.b=rec(config(1),['C']);self.out=rec(config(),['A','B','C'])
    def narrow(self):return verify_join([self.a,self.b],self.out,method='annexb-copy',reencoded=False,allow_narrow_annexb=True,in_band_parameter_sets=True)
    def test_strict_default_matching_signatures(self):
        b=rec(config(),['C']);p=plan_join([self.a,b]);self.assertEqual(p['method'],'strict-copy')
        r=verify_join([self.a,b],self.out,method='strict-copy',reencoded=False);self.assertEqual(r['frames'],3);self.assertFalse(r['production_ready'])
    def test_strict_default_refuses_pps_difference(self):
        with self.assertRaises(JoinError):plan_join([self.a,self.b])
    def test_optional_exact_l0_only(self):
        self.assertEqual(narrow_pair(config(),config(1)),(2,1));r=self.narrow()
        self.assertEqual(r['status'],'EXACT_DECODED_JOIN_RECEIPT_MATCH');self.assertFalse(r['fallback_reencode'])
    def test_sps_difference_refused(self):
        self.b=rec(config(1,sps_tag=2),['C'])
        with self.assertRaises(JoinError):self.narrow()
    def test_l1_nonallowed(self):
        self.b=rec(config(1,l1=1),['C'])
        with self.assertRaises(JoinError):self.narrow()
    def test_weighted_pred_nonallowed(self):
        self.b=rec(config(1,weighted=1),['C'])
        with self.assertRaises(JoinError):self.narrow()
    def test_pps_id_and_slice_groups_refused(self):
        for p in (config(1,pid=1),config(1,groups=1),config(1,seq=1)):
            self.b=rec(p,['C'])
            with self.assertRaises(JoinError):self.narrow()
    def test_incompatible_metadata(self):
        for key,value in [('width',720),('color_range','tv'),('has_b_frames',0),('profile','Main')]:
            self.b=rec(config(1),['C']);self.b['signature'][key]=value
            with self.assertRaises(JoinError):self.narrow()
    def test_full_ordered_md5_mismatch(self):
        self.out=rec(config(),['A','C','B'])
        with self.assertRaises(JoinError):self.narrow()
        self.out=rec(config(),['A','B'])
        with self.assertRaises(JoinError):self.narrow()
    def test_missing_timestamps_and_nonmonotonic(self):
        for pts in ([],[0,512,512],[0,512,1536],[0,True,1024]):
            self.out['decoded_pts']=pts
            with self.assertRaises(JoinError):self.narrow()
    def test_warnings_exit_and_missing_warning_evidence(self):
        for key,value in [('decoder_warnings',['concealing error']),('decoder_exit_code',1),('decoder_warnings',None)]:
            self.out=rec(config(),['A','B','C']);self.out[key]=value
            with self.assertRaises(JoinError):self.narrow()
    def test_corrupt_avcc_and_hash(self):
        av=config()
        for q in (av[:10],av+b'\x00',av[:5]+b'\xe2'+av[6:],b'\x00'*24, av[:4]+b'\xfc'+av[5:]):
            with self.assertRaises(JoinError):parse_avcc(q)
        self.b['extradata_sha256']='b'*64
        with self.assertRaises(JoinError):self.narrow()
    def test_no_reencode_or_implicit_inband(self):
        for args in ({'reencoded':True,'in_band_parameter_sets':True},{'reencoded':False,'in_band_parameter_sets':False}):
            with self.assertRaises(JoinError):verify_join([self.a,self.b],self.out,method='annexb-copy',allow_narrow_annexb=True,**args)
    def test_output_must_match_first_stream(self):
        self.out=rec(config(1),['A','B','C'])
        with self.assertRaises(JoinError):self.narrow()
    def test_same_signatures_stay_strict_even_optional(self):
        b=rec(config(),['C']);self.assertEqual(plan_join([self.a,b],allow_narrow_annexb=True)['method'],'strict-copy')
        with self.assertRaises(JoinError):verify_join([self.a,b],self.out,method='annexb-copy',reencoded=False,allow_narrow_annexb=True,in_band_parameter_sets=True)
    def test_missing_explicit_no_reencode_attestation(self):
        with self.assertRaises(TypeError):verify_join([self.a,self.b],self.out,method='annexb-copy',allow_narrow_annexb=True,in_band_parameter_sets=True)
    def test_source_warning_rejected_even_output_clean(self):
        self.a['decoder_warnings']=['bad source']
        with self.assertRaises(JoinError):self.narrow()
    def test_invalid_stream_or_duration(self):
        for k,v in [('audio_stream_count',1),('duration_ts',0),('stream_count',2)]:
            self.b=rec(config(1),['C']);self.b[k]=v
            with self.assertRaises(JoinError):self.narrow()
if __name__=='__main__':unittest.main()

import copy
import hashlib
import unittest
from mp4_clock_advisory import compare, ClockError

def h(v, algo="sha256"):
    return hashlib.new(algo, v.encode()).hexdigest()

def fixture():
    n,step=6,100
    # B frames reorder PTS in decode order, while DTS stays monotonic.
    order=[0,2,1,4,3,5]
    before=dict(container="mp4",streams=1,video_streams=1,audio_streams=0,
        signature=dict(codec="h264",codec_tag="avc1",width=360,height=640,pix_fmt="yuv420p",extradata_sha256=h("extradata")),
        fps=[25,1],time_base=[1,2500],track_duration_ticks=500,container_duration=[1,5],
        packets=[dict(pts=x*step,dts=(i-1)*step,duration=step,size=i+100,flags="K__" if i==0 else "___",sha256=h("packet"+str(i))) for i,x in enumerate(order)],
        decoded_pts=[i*step for i in range(n)],decoded_md5=[h("frame"+str(i),"md5") for i in range(n)],
        decoder_exit=0,decoder_warnings=[],media_sha256=h("before"))
    after=copy.deepcopy(before)
    after.update(track_duration_ticks=600,container_duration=[6,25],media_sha256=h("after"))
    return before,after

class TestClock(unittest.TestCase):
    def good(self,b,a):
        return compare(b,a,independently_verified=True,originals_unchanged=True)
    def test_bframes_and_exact_rational(self):
        b,a=fixture();r=self.good(b,a)
        self.assertEqual(r["duration"],[6,25]);self.assertEqual(r["frames"],6)
        self.assertFalse(r["production_ready"]);self.assertFalse(r["overrides_actual_gate"])
        self.assertFalse(r["auto_repair_performed"]);self.assertTrue(r["original_track_metadata_was_short"])
    def test_track_original_exact_also_allowed(self):
        b,a=fixture();b["track_duration_ticks"]=600
        self.assertFalse(self.good(b,a)["original_track_metadata_was_short"])
    def test_strict_attestation_required(self):
        b,a=fixture()
        for kw in ({},{"independently_verified":1,"originals_unchanged":True},{"independently_verified":True,"originals_unchanged":False}):
            with self.assertRaises(ClockError):compare(b,a,**kw)
    def test_missing_decoded(self):
        b,a=fixture();del a["decoded_md5"]
        with self.assertRaises(ClockError):self.good(b,a)
    def test_short_packet_array(self):
        b,a=fixture();a["packets"].pop()
        with self.assertRaises(ClockError):self.good(b,a)
    def test_packet_hash_change(self):
        b,a=fixture();a["packets"][2]["sha256"]=h("bad")
        with self.assertRaises(ClockError):self.good(b,a)
    def test_packet_flags_change(self):
        b,a=fixture();a["packets"][2]["flags"]="K__"
        with self.assertRaises(ClockError):self.good(b,a)
    def test_packet_size_change(self):
        b,a=fixture();a["packets"][2]["size"]+=1
        with self.assertRaises(ClockError):self.good(b,a)
    def test_packet_duration_change(self):
        b,a=fixture();a["packets"][2]["duration"]-=1
        with self.assertRaises(ClockError):self.good(b,a)
    def test_duplicate_and_nonuniform_pts(self):
        for bad in (0,201):
            b,a=fixture();a["packets"][1]["pts"]=bad;b["packets"][1]["pts"]=bad
            with self.assertRaises(ClockError):self.good(b,a)
    def test_dts_nonuniform_even_matching(self):
        b,a=fixture();a["packets"][1]["dts"]=1;b["packets"][1]["dts"]=1
        with self.assertRaises(ClockError):self.good(b,a)
    def test_decoded_clock_mismatch(self):
        b,a=fixture();a["decoded_pts"][2]=True
        with self.assertRaises(ClockError):self.good(b,a)
    def test_decoded_md5_mismatch(self):
        b,a=fixture();a["decoded_md5"][2]=h("alien","md5")
        with self.assertRaises(ClockError):self.good(b,a)
    def test_corrected_track_duration_mismatch(self):
        b,a=fixture();a["track_duration_ticks"]=599
        with self.assertRaises(ClockError):self.good(b,a)
    def test_more_than_one_frame_short(self):
        b,a=fixture();b["container_duration"]=[4,25]
        with self.assertRaises(ClockError):self.good(b,a)
    def test_wrong_container_duration(self):
        b,a=fixture();a["container_duration"]=[239,1000]
        with self.assertRaises(ClockError):self.good(b,a)
    def test_decoder_warning(self):
        b,a=fixture();b["decoder_warnings"]=["decode warning"]
        with self.assertRaises(ClockError):self.good(b,a)
    def test_signature_change(self):
        b,a=fixture();a["signature"]["extradata_sha256"]=h("different")
        with self.assertRaises(ClockError):self.good(b,a)
    def test_unchanged_container_digest(self):
        b,a=fixture();a["media_sha256"]=b["media_sha256"]
        with self.assertRaises(ClockError):self.good(b,a)
    def test_repeated_identical_decoded_pixels_allowed(self):
        b,a=fixture();b["decoded_md5"][1]=b["decoded_md5"][0];a["decoded_md5"]=b["decoded_md5"][:]
        self.assertTrue(self.good(b,a)["decoded_sequence_identity"])
    def test_wrong_streams(self):
        b,a=fixture();a["audio_streams"]=1
        with self.assertRaises(ClockError):self.good(b,a)
    def test_nonintegral_native_clock(self):
        b,a=fixture();a["fps"]=[30000,1001]
        with self.assertRaises(ClockError):self.good(b,a)
    def test_original_inputs_unchanged(self):
        b,a=fixture();prior=copy.deepcopy((b,a));self.good(b,a);self.assertEqual(prior,(b,a))

if __name__ == "__main__":
    unittest.main()

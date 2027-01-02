import unittest,struct
from fractions import Fraction
from webp_clock import inspect,plan_retime,_clock

# Synthetic structurally-shaped bitstreams, intentionally not decoded pictures.
def u24(n):return n.to_bytes(3,'little')
def chunk(tag,b):return tag+struct.pack('<I',len(b))+b+(b'\0'if len(b)&1 else b'')
def frame(duration,i=0,*,x=0,y=0,w=4,h=4,flag=0,inner=None):
    if inner is None:
        b=bytes([0x2f])+((w-1)|((h-1)<<14)).to_bytes(4,'little')+bytes([i%256])
        inner=chunk(b'VP8L',b)
    return chunk(b'ANMF',u24(x)+u24(y)+u24(w-1)+u24(h-1)+u24(duration)+bytes([flag])+inner)
def riff(b):return b'RIFF'+struct.pack('<I',len(b)+4)+b'WEBP'+b
def webp(durations,*,flags=2,frames=None):
    return riff(chunk(b'VP8X',bytes([flags,0,0,0])+u24(3)+u24(3))+chunk(b'ANIM',bytes(6))+b''.join(frames if frames is not None else [frame(d,i)for i,d in enumerate(durations)]))
def hashes(b):return [f.payload_sha256 for f in inspect(b)['frames']]
def fix(b,num=15,den=1,expected=None):return plan_retime(b,fps_num=num,fps_den=den,expected_slot_hashes=hashes(b) if expected is None else expected)
class TestClock(unittest.TestCase):
    def test_260(self):
        ds=[67,66,67]*86+[66,66];b=webp(ds);o,r=fix(b)
        self.assertEqual(r['slot_count'],260);self.assertEqual(r['planned_duration_ms'],17333);self.assertLessEqual(Fraction(r['max_absolute_boundary_error_ms']),Fraction(1,2));self.assertEqual(hashes(b),hashes(o));self.assertFalse(r['production_ready'])
    def test_fractional(self):
        i,b,d,e=_clock(1000,30000,1001);self.assertLessEqual(e,Fraction(1,2));self.assertEqual(sum(d),b[-1])
    def test_tie_rounding_absolute(self):self.assertEqual(_clock(3,16,1)[2],[63,62,63])
    def test_non_duration_exact(self):
        b=webp([66,67,67]);o,r=fix(b);allowed={k for f in inspect(b)['frames'] for k in range(f.duration_offset,f.duration_offset+3)}
        self.assertTrue(all(a==z or i in allowed for i,(a,z) in enumerate(zip(b,o))));self.assertTrue(r['all_non_duration_bytes_equal'])
    def test_idempotent(self):
        b=webp([66,67]);o,_=fix(b);again,r=fix(o);self.assertEqual(o,again);self.assertEqual(r['changed_slot_indices'],[])
    def test_missing_slot(self):
        b=webp([67,67]);h=hashes(b)
        with self.assertRaises(ValueError):fix(b,expected=h+[h[-1]])
    def test_reorder(self):
        b=webp([67,67])
        with self.assertRaises(ValueError):fix(b,expected=hashes(b)[::-1])
    def test_truncated(self):
        with self.assertRaises(ValueError):inspect(webp([67])[:-1])
    def test_trailing(self):
        with self.assertRaises(ValueError):inspect(webp([67])+b'xx')
    def test_bad_riff(self):
        with self.assertRaises(ValueError):inspect(b'RIFF'+bytes(8))
    def test_overlapping_chunk(self):
        b=bytearray(webp([67]));p=b.index(b'ANMF');b[p+4:p+8]=(0xffffffff).to_bytes(4,'little')
        with self.assertRaises(ValueError):inspect(bytes(b))
    def test_rect_outside(self):
        with self.assertRaises(ValueError):inspect(webp([],frames=[frame(67,x=1)]))
    def test_reserved(self):
        with self.assertRaises(ValueError):inspect(webp([],frames=[frame(67,flag=128)]))
    def test_no_anim_flag(self):
        with self.assertRaises(ValueError):inspect(webp([67],flags=0))
    def test_duplicate_inner(self):
        inner=chunk(b'VP8L',b'\x2f'+bytes(5))*2
        with self.assertRaises(ValueError):inspect(webp([],frames=[frame(67,inner=inner)]))
    def test_invalid_dimensions(self):
        inner=chunk(b'VP8L',b'\x2f'+bytes(5))
        with self.assertRaises(ValueError):inspect(webp([],frames=[frame(67,inner=inner)]))
    def test_not_rounding_only(self):
        b=webp([70,66])
        with self.assertRaises(ValueError):fix(b)
    def test_short_duration(self):
        with self.assertRaises(ValueError):inspect(webp([10]))
    def test_wrong_hash(self):
        with self.assertRaises(ValueError):fix(webp([67]),expected=['0'*64])
    def test_unknown_chunk(self):
        b=webp([67]);bad=riff(b[12:]+chunk(b'JUNK',b'abc'))
        with self.assertRaises(ValueError):inspect(bad)
    def test_nonzero_padding(self):
        b=webp([67]);bad=riff(b[12:]+b'EXIF'+struct.pack('<I',1)+b'xy')
        with self.assertRaises(ValueError):inspect(bad)
    def test_duplicate_anim(self):
        b=webp([67]);bad=riff(b[12:]+chunk(b'ANIM',bytes(6)))
        with self.assertRaises(ValueError):inspect(bad)
    def test_rational_bad(self):
        with self.assertRaises(ValueError):fix(webp([67]),num=0)
if __name__=='__main__':unittest.main()

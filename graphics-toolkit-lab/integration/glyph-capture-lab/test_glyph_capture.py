"""Pure synthetic boundary tests; no media generation/external commands."""
import unittest
import audit_capture as a
class GlyphBoundary(unittest.TestCase):
    def test_tiny_invalid_buffer(self):
        with self.assertRaises(ValueError):a.extract(b"")
    def test_blank_mask(self):
        with self.assertRaises(ValueError):a.extract(bytes(a.W*a.H*4))
    def test_wrong_color(self):
        b=bytearray(a.W*a.H*4);b[:4]=bytes((1,2,3,255))
        with self.assertRaises(ValueError):a.extract(bytes(b))
    def test_premultiplied_fragment(self):
        b=bytearray(a.W*a.H*4)
        p=(2*a.W+3)*4;b[p:p+4]=bytes([255]*4)
        r,m,pins=a.extract(bytes(b))
        self.assertEqual((r.x0,r.y0,r.x1,r.y1),(3,2,4,3));self.assertEqual(m,b'\xff');self.assertEqual(pins['foreground_rgb'],[255]*3)
if __name__=="__main__":unittest.main()

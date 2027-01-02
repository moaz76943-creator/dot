import unittest
import numpy as np
from matte_leakage import inspect,_neighbor


def fixture():
    rng=np.random.default_rng(44); p=rng.integers(40,190,(48,48,3),dtype=np.uint8); rgb=p.copy()
    a=np.zeros((48,48),np.uint8); a[14:34,14:34]=255
    k=np.zeros_like(a,dtype=bool); k[15:20,15:33]=True
    h=np.zeros_like(k); h[24:30,22:28]=True; a[h]=0
    rgb[a>0]=220
    c=[np.zeros_like(k),np.zeros_like(k)]; c[0][3:12,3:12]=True; c[1][36:45,36:45]=True
    return rgb,p,a,c,h,k

class Tests(unittest.TestCase):
    def check(self, f): return inspect(*f)
    def test_clean(self): self.assertEqual(self.check(fixture())['status'],'PASS_ADVISORY')
    def test_hole_leak(self):
        f=fixture(); f[2][f[4]]=255
        r=self.check(f); self.assertEqual(r['status'],'FAIL_ADVISORY');self.assertEqual(r['plate_like_visible_hole_pixels'],36)
    def test_plate_like_object(self):
        f=fixture(); f[0][f[5]]=f[1][f[5]]
        r=self.check(f);self.assertNotEqual(r['status'],'FAIL_ADVISORY');self.assertGreater(r['known_object_plate_like_pixels'],0);self.assertEqual(r['known_object_alpha_loss_pixels'],0)
    def test_unresolved_hole(self):
        f=fixture();f[2][f[4]]=255;f[0][f[4]]=240
        self.assertEqual(self.check(f)['status'],'AMBIGUOUS')
    def test_alignment(self):
        f=list(fixture());f[1]=_neighbor(f[1],-1,2,0)
        r=self.check(f);self.assertEqual(r['registration_shift_xy'],[-2,1]);self.assertEqual(r['status'],'PASS_ADVISORY')
    def test_flat_registration(self):
        f=fixture();f[1][:]=100
        for c in f[3]: f[0][c]=100
        self.assertEqual(self.check(f)['status'],'AMBIGUOUS')
    def test_misalignment(self):
        f=fixture();f[1][:]=0; self.assertEqual(self.check(f)['status'],'AMBIGUOUS')
    def test_dark_boundary(self):
        f=fixture();f[0][14,15:33]=10;f[2][14,15:33]=128
        r=self.check(f);self.assertGreater(r['boundary_dark_pixels'],0);self.assertEqual(r['status'],'AMBIGUOUS')
    def test_pale_boundary(self):
        f=fixture();f[0][f[5]]=110;f[0][14,15:33]=250;f[2][14,15:33]=128
        r=self.check(f);self.assertGreater(r['boundary_pale_pixels'],0)
    def test_shaded_object_loss(self):
        f=fixture();f[0][f[5]]=10;f[2][f[5]]=0
        self.assertEqual(self.check(f)['status'],'FAIL_ADVISORY')
    def test_overlap_control(self):
        f=fixture();f[3][0][:]=True
        with self.assertRaises(ValueError): self.check(f)
    def test_malformed(self):
        f=list(fixture());f[2]=f[2].astype(float)
        with self.assertRaises(ValueError): self.check(f)
    def test_no_mutation(self):
        f=fixture(); before=[x.copy() for x in (f[0],f[1],f[2],f[4],f[5],*f[3])];r=self.check(f)
        for x,y in zip(before,(f[0],f[1],f[2],f[4],f[5],*f[3])):self.assertTrue(np.array_equal(x,y))
        self.assertFalse(r['production_ready']);self.assertFalse(r['overrides_actual_gate']);self.assertFalse(r['edit_performed'])

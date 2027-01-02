import unittest
import numpy as np
from subject_motion import bilinear,compare,mask_rects
H,W=160,100

def scene(x=40):
    r=np.random.default_rng(2027); base=r.integers(28,180,(H,W)).astype(np.float32)
    # A high-contrast object over independent fixed texture.
    base[48:103,x:x+26]=230
    base[53:98:5,x+4:x+22]=60
    return base

def camera(image,s=1.,dx=0,dy=0):
    yy,xx=np.indices(image.shape).astype(float);cx=(W-1)/2;cy=(H-1)/2
    out,ok=bilinear(image,(xx-cx-dx)/s+cx,(yy-cy-dy)/s+cy)
    return np.where(ok,out,0).astype(np.float32)

hero=mask_rects((H,W),[(.30,.20,.83,.76)])
bg=mask_rects((H,W),[(.10,.08,.90,.19),(.10,.80,.90,.93),(.10,.20,.28,.76),(.85,.20,.90,.76)])

class SubjectMotion(unittest.TestCase):
 def test_pan_only(self):
    a=scene();b=camera(a,dx=4,dy=-3);r=compare(a,b,hero,bg)
    self.assertEqual(r['status'],'CAMERA_ONLY_OR_LOW_LOCAL_CHANGE',r)
    self.assertEqual((r['fit']['dx'],r['fit']['dy']),(4,-3))
    self.assertLess(r['hero_aligned_mae'],.1)
 def test_zoom_pan_only(self):
    a=scene();b=camera(a,s=1.03,dx=2,dy=-2);r=compare(a,b,hero,bg)
    # interpolation of random high-frequency texture cannot have zero loss;
    # no confident local motion if hero residual is explained by background.
    self.assertIn(r['status'],['CAMERA_ONLY_OR_LOW_LOCAL_CHANGE','UNKNOWN'],r)
 def test_moving_object_with_pan(self):
    a=scene();b=camera(scene(49),dx=4,dy=-3);r=compare(a,b,hero,bg)
    self.assertEqual(r['status'],'LOCAL_HERO_RESIDUAL',r)
    self.assertGreater(r['hero_minus_bg_residual'],4)
 def test_frozen(self):
    a=scene();r=compare(a,a,hero,bg);self.assertEqual(r['status'],'LOW_HERO_CHANGE',r)
 def test_flat_background_unknown(self):
    a=np.zeros((H,W),np.float32);a[50:100,40:60]=200
    b=camera(a,dx=4);r=compare(a,b,hero,bg);self.assertEqual(r['status'],'UNKNOWN',r)
 def test_roi_overlap_rejects(self):
    a=scene()
    with self.assertRaises(ValueError):compare(a,a,hero,hero)
if __name__=='__main__':unittest.main()

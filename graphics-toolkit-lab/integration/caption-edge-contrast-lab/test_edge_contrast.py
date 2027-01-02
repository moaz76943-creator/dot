import unittest,numpy as np
from edge_contrast import audit as declared_audit

def audit(raw,final,mask):return declared_audit(raw,final,mask,mask_format="straight-rgba")
from scipy.ndimage import binary_dilation

def fixture(bg=230,fill=255,outline=20,stroke=True,stroke_actual=None,erase_fill=False,complex_glyph=False):
    raw=np.full((32,48,3),bg,np.uint8);fin=raw.copy();mask=np.zeros((32,48,4),np.uint8);core=np.zeros((32,48),bool);core[8:24,10:15]=True;core[8:24,24:29]=True
    if complex_glyph:core[8:12,10:29]=True;core[16:20,10:29]=True
    edge=binary_dilation(core,structure=np.ones((3,3),bool),iterations=2)&~core
    if stroke:mask[edge]=[outline,outline,outline,255];fin[edge]=outline if stroke_actual is None else stroke_actual
    mask[core]=[fill,fill,fill,255];fin[core]=bg if erase_fill else fill
    return raw,fin,mask
class Tests(unittest.TestCase):
 def test_bright_background_dark_outline_local_rescue(self):
    r=audit(*fixture());self.assertLess(r['fill_bg_p05'],4.5);self.assertEqual(r['status'],'ADVISORY_LOCAL_OUTLINE_RESCUE_CANDIDATE');self.assertEqual(r['low_fill_boundary_rescued_fraction'],1);self.assertFalse(r['production_ready'])
 def test_filled_counters_remain_unresolved(self):
    r=audit(*fixture(complex_glyph=True));self.assertLess(r['paired_boundary_fraction'],1);self.assertEqual(r['status'],'HOLD_OUTLINE_VISIBILITY_UNRESOLVED')
 def test_no_outline_low_fill_hold(self):
    r=audit(*fixture(stroke=False));self.assertEqual(r['status'],'HOLD_OUTLINE_VISIBILITY_UNRESOLVED');self.assertEqual(r['low_fill_boundary_rescued_fraction'],0)
 def test_expected_outline_but_actual_erased(self):
    r=audit(*fixture(stroke_actual=230));self.assertEqual(r['status'],'HOLD_OUTLINE_VISIBILITY_UNRESOLVED');self.assertLess(r['paired_fill_stroke_p05'],4.5)
 def test_missing_fill_identity_independent_hold(self):
    r=audit(*fixture(bg=150,erase_fill=True));self.assertEqual(r['status'],'HOLD_FILL_IDENTITY_ERROR');self.assertGreater(r['fill_error_over40_fraction'],.1)
 def test_dark_background_fill_clear_without_stroke(self):
    r=audit(*fixture(bg=16,stroke=False));self.assertEqual(r['status'],'ADVISORY_FILL_OK_VISUAL_REVIEW_REQUIRED');self.assertGreater(r['fill_bg_p05'],4.5);self.assertFalse(r['production_ready'])
 def test_black_stroke_merges_dark_bg_but_clear_white_fill_not_rejected(self):
    r=audit(*fixture(bg=20,outline=20));self.assertEqual(r['status'],'ADVISORY_FILL_OK_VISUAL_REVIEW_REQUIRED');self.assertGreater(r['fill_bg_p05'],4.5);self.assertGreater(r['all_boundary_inner_visible_fraction'],.95);self.assertEqual(r['all_boundary_outer_visible_fraction'],0);self.assertFalse(r['production_ready'])
 def test_actual_partially_eroded_stroke_not_credited(self):
    a,b,c=fixture();edge=(c[...,3]>0)&(c[...,:3].max(2)<90);y,x=np.indices(edge.shape);erased=edge&(x<20);b[erased]=a[erased];r=audit(a,b,c);self.assertEqual(r['status'],'HOLD_OUTLINE_VISIBILITY_UNRESOLVED');self.assertLess(r['low_fill_boundary_inner_visible_fraction'],.95)
 def test_bad_adjacent_edge_despite_dark_actual_stroke(self):
    raw,fin,mask=fixture(bg=230);outside=mask[...,3]==0;fin[outside]=20;raw[outside]=20;r=audit(raw,fin,mask);self.assertEqual(r['status'],'HOLD_OUTLINE_VISIBILITY_UNRESOLVED');self.assertLess(r['paired_stroke_bg_adjacent_p05'],3);self.assertGreater(r['low_fill_boundary_inner_visible_fraction'],.95);self.assertEqual(r['low_fill_boundary_outer_visible_fraction'],0)
 def test_missing_mask_hold(self):
    a=np.zeros((10,10,3),np.uint8);m=np.zeros((10,10,4),np.uint8);self.assertEqual(audit(a,a,m)['status'],'HOLD_NO_GLYPH_MASK')
 def test_bad_input_rejected(self):
    a,b,c=fixture();self.assertRaises(ValueError,audit,a,b[:2],c);self.assertRaises(ValueError,audit,a.astype(float),b,c)
 def test_weak_antialias_not_credited(self):
    a,b,c=fixture();edge=(c[...,3]>0)&(c[...,:3].max(2)<90);c[edge,3]=80;r=audit(a,b,c);self.assertEqual(r['stroke_pixels'],0);self.assertEqual(r['status'],'HOLD_OUTLINE_VISIBILITY_UNRESOLVED')
 def test_explicit_mask_format_required(self):
    a,b,c=fixture();self.assertRaises(TypeError,declared_audit,a,b,c);self.assertRaises(ValueError,declared_audit,a,b,c,mask_format="unknown")
 def test_premultiplied_mask_rgb_exceeds_alpha_rejected(self):
    a,b,c=fixture();c[0,0]=[255,255,255,0];self.assertRaises(ValueError,declared_audit,a,b,c,mask_format="premultiplied-on-black")
 def test_nonopaque_core_both_formats_equivalent(self):
    a,b,c=fixture(bg=30);core=c[...,:3].max(2)>160;c[core]=[240,200,180,230]
    premul=c.copy();premul[...,:3]=((c[...,:3].astype(np.uint16)*c[...,3,None].astype(np.uint16)+127)//255).astype(np.uint8)
    b[core]=(premul[...,:3][core].astype(np.uint16)+(a[core].astype(np.uint16)*25+127)//255).astype(np.uint8)
    p=declared_audit(a,b,premul,mask_format="premultiplied-on-black");q=declared_audit(a,b,c,mask_format="straight-rgba")
    self.assertEqual(p,q);self.assertEqual(p["fill_mae"],0);self.assertEqual(p["fill_error_over40_fraction"],0)
 def test_ndarray_subclass_rejected(self):
    a,b,c=fixture()
    class Sub(np.ndarray):pass
    self.assertRaises(ValueError,declared_audit,a.view(Sub),b,c,mask_format="straight-rgba")
if __name__=='__main__':unittest.main()

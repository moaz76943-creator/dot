import unittest
import numpy as np
from caption_outline import inspect,_expand

def fixture(bg=245,fill=255,stroke=0):
    clean=np.full((64,96,3),bg,np.uint8);final=clean.copy()
    f=np.zeros(clean.shape[:2],bool);f[20:40,20:65]=True
    # independently synthetic, deterministic ring, not inferred from final pixels
    s=_expand(_expand(f))&~f
    final[f]=fill;final[s]=stroke
    return clean,final,f,s

def got(x):return inspect(*x,verified_independent_inputs=True)

class Tests(unittest.TestCase):
    def test_pale_paper_black_outline(self):
        r=got(fixture())
        self.assertEqual(r["status"],"OUTLINE_CONTRAST_SUPPORT_OBSERVED_ADVISORY_ONLY")
        self.assertTrue(r["fill_only_below_reference"])
        self.assertGreater(r["stroke_vs_clean_background"]["p05"],4.5)
        self.assertGreater(r["adjacent_fill_vs_stroke"]["p05"],4.5)
        self.assertFalse(r["production_ready"]);self.assertFalse(r["overrides_actual_gate"]);self.assertFalse(r["threshold_changed"])
    def test_dark_bg_black_outline_weak(self):
        r=got(fixture(bg=0))
        self.assertEqual(r["status"],"HOLD_OUTLINE_EVIDENCE")
        self.assertFalse(r["fill_only_below_reference"])
        self.assertEqual(r["stroke_vs_clean_background"]["p05"],1)
    def test_dark_bg_bright_ring_dark_fill(self):
        r=got(fixture(bg=0,fill=0,stroke=255))
        self.assertEqual(r["status"],"OUTLINE_CONTRAST_SUPPORT_OBSERVED_ADVISORY_ONLY")
        self.assertTrue(r["fill_only_below_reference"])
    def test_pale_ring_weak(self):
        r=got(fixture(bg=245,fill=255,stroke=185))
        self.assertEqual(r["status"],"HOLD_OUTLINE_EVIDENCE")
    def test_same_fill_stroke_weak(self):
        r=got(fixture(bg=245,fill=0,stroke=0))
        self.assertEqual(r["status"],"HOLD_OUTLINE_EVIDENCE")
        self.assertEqual(r["adjacent_fill_vs_stroke"]["p05"],1)
    def test_absent_stroke(self):
        x=list(fixture());x[3][:]=False
        self.assertEqual(got(x)["status"],"HOLD_OUTLINE_EVIDENCE")
    def test_disconnected_ring(self):
        x=list(fixture());x[3][:]=False;x[3][2:8,3:60]=True
        x[1]=x[0].copy();x[1][x[2]]=255;x[1][x[3]]=0
        self.assertIn("disconnected",got(x)["reason"])
    def test_partial_ring_missing_side(self):
        x=list(fixture());x[3][40:]=False
        x[1]=x[0].copy();x[1][x[2]]=255;x[1][x[3]]=0
        self.assertEqual(got(x)["status"],"HOLD_OUTLINE_EVIDENCE")
    def test_overlap_masks(self):
        x=list(fixture());x[3][22,22]=True
        self.assertIn("overlapping",got(x)["reason"])
    def test_missing_attestation(self):
        self.assertEqual(inspect(*fixture())["status"],"HOLD_OUTLINE_EVIDENCE")
        self.assertEqual(inspect(*fixture(),verified_independent_inputs=1)["status"],"HOLD_OUTLINE_EVIDENCE")
    def test_missing_inputs(self):
        x=list(fixture());x[1]=None
        self.assertIn("missing",got(x)["reason"])
    def test_misaligned_background(self):
        x=list(fixture());outside=~(x[2]|x[3]);x[1][outside]=30
        self.assertIn("registration",got(x)["reason"])
    def test_wrong_mask_shift(self):
        x=list(fixture());x[2]=np.roll(x[2],10,axis=0);x[3]=np.roll(x[3],10,axis=0)
        self.assertEqual(got(x)["status"],"HOLD_OUTLINE_EVIDENCE")
    def test_shape_invalid(self):
        x=list(fixture());x[2]=x[2][:,:-1]
        with self.assertRaises(ValueError):got(x)
    def test_wrong_dtype(self):
        x=list(fixture());x[3]=x[3].astype(np.uint8)
        with self.assertRaises(ValueError):got(x)
    def test_too_few_fill_samples(self):
        x=list(fixture());x[2][:]=False;x[2][22,22]=True
        self.assertIn("insufficient",got(x)["reason"])
    def test_unchanged_actual_stroke(self):
        x=list(fixture());x[1][x[3]]=x[0][x[3]]
        self.assertEqual(got(x)["status"],"HOLD_OUTLINE_EVIDENCE")
    def test_input_immutable(self):
        x=fixture();copies=[a.copy() for a in x];r=got(x)
        self.assertTrue(all(np.array_equal(a,b) for a,b in zip(x,copies)))
        self.assertFalse(r["edit_performed"])

if __name__=="__main__":unittest.main()

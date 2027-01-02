import unittest
import numpy as np
from advisory import inspect

ATTEST=dict(same_call_layers_verified=True,stock_composite_verified=True,
            independent_glyph_identity_verified=True,aligned_clean_verified=True,
            native_resolution_verified=True,full_glyph_coverage_verified=True)

def fixture(background=220,width=2,alpha=255,second=False):
    shape=(64,80)
    clean=np.full((*shape,3),background,np.uint8)
    fa=np.zeros(shape,np.uint8); oa=fa.copy()
    fo=np.zeros(shape,np.uint16); oo=fo.copy()
    for id,(y,x) in enumerate([(20,20),(20,48)] if second else [(20,20)],1):
        oa[y-width:y+12+width,x-width:x+12+width]=alpha
        oo[y-width:y+12+width,x-width:x+12+width]=id
        fa[y:y+12,x:x+12]=255; fo[y:y+12,x:x+12]=id
        # Actual layer overlap retained beneath fill, unlike a disjoint inferred mask.
    final=clean.copy()
    ring=oa>0
    final[ring]=(clean[ring].astype(np.uint16)*(255-oa[ring,None].astype(np.uint16))//255).astype(np.uint8)
    final[fa>0]=255
    return [clean,final,final.copy(),fa,oa,fo,oo]


class OutlineTests(unittest.TestCase):
    def test_bright_wood_like(self):
        q=inspect(*fixture(),**ATTEST)
        self.assertEqual(q["status"],"DARK_OUTLINE_EDGE_SUPPORT_ADVISORY_ONLY")
        self.assertLess(q["raw_fill_background"]["p05"],4.5)
        self.assertEqual(q["min_glyph_supported_edge_fraction"],1)
        self.assertFalse(q["overrides_actual_gate"])
    def test_mixed_background_dark_edge(self):
        f=fixture(); f[0][:,:26]=20
        # recompose exact same-call synthetic image
        f[1]=f[0].copy(); f[1][f[4]>0]=0; f[1][f[3]>0]=255;f[2]=f[1].copy()
        q=inspect(*f,**ATTEST)
        self.assertEqual(q["status"],"HOLD")
        self.assertEqual(q["reason"],"WEAK_OR_THIN_DARK_OUTLINE_PER_GLYPH")
    def test_thin_outline(self):
        q=inspect(*fixture(width=1),**ATTEST)
        self.assertEqual(q["reason"],"WEAK_OR_THIN_DARK_OUTLINE_PER_GLYPH")
    def test_low_alpha(self):
        q=inspect(*fixture(alpha=70),**ATTEST)
        self.assertEqual(q["reason"],"NO_STRONG_EXCLUSIVE_OUTLINE")
    def test_absent(self):
        f=fixture();f[4][:]=0;f[6][:]=0;f[1]=f[0].copy();f[1][f[3]>0]=255;f[2]=f[1].copy()
        self.assertEqual(inspect(*f,**ATTEST)["reason"],"NO_STRONG_EXCLUSIVE_OUTLINE")
    def test_dark_background_alone_not_outline(self):
        q=inspect(*fixture(background=12),**ATTEST)
        self.assertEqual(q["reason"],"WEAK_OR_THIN_DARK_OUTLINE_PER_GLYPH")
        self.assertGreater(q["raw_fill_background"]["p05"],4.5)
    def test_mismatch_composite(self):
        f=fixture();f[2][0,0]=0
        self.assertEqual(inspect(*f,**ATTEST)["reason"],"COMPOSITE_MISMATCH")
    def test_missing_same_call(self):
        a=dict(ATTEST,same_call_layers_verified=False)
        self.assertEqual(inspect(*fixture(),**a)["reason"],"MISSING_INDEPENDENT_SAME_CALL_PROVENANCE")
    def test_missing_glyph_identity(self):
        a=dict(ATTEST,independent_glyph_identity_verified=False)
        self.assertEqual(inspect(*fixture(),**a)["reason"],"MISSING_INDEPENDENT_SAME_CALL_PROVENANCE")
    def test_wrong_owner(self):
        f=fixture();f[6][20,20]=2
        self.assertEqual(inspect(*f,**ATTEST)["reason"],"ORPHAN_OUTLINE")
    def test_misaligned_clean(self):
        f=fixture();f[0][0,0]=0
        self.assertEqual(inspect(*f,**ATTEST)["reason"],"CLEAN_REGISTRATION_OR_OTHER_LAYER")
    def test_per_glyph_not_average(self):
        f=fixture(second=True)
        # Remove all but one-pixel ring around second glyph, retain first.
        ix=(f[6]==2);f[4][ix]=0;f[6][ix]=0
        f[4][19:33,47:61]=255;f[6][19:33,47:61]=2
        f[1]=f[0].copy();f[1][f[4]>0]=0;f[1][f[3]>0]=255;f[2]=f[1].copy()
        q=inspect(*f,**ATTEST);self.assertEqual(q["reason"],"WEAK_OR_THIN_DARK_OUTLINE_PER_GLYPH")
        self.assertEqual(q["glyphs"][0]["supported_edge_fraction"],1)
        self.assertEqual(q["glyphs"][1]["supported_edge_fraction"],0)
    def test_edge_clip(self):
        f=fixture()
        f[3][:]=0;f[5][:]=0;f[4][:]=0;f[6][:]=0
        f[3][0:12,20:32]=255;f[5][0:12,20:32]=1
        f[4][0:14,18:34]=255;f[6][0:14,18:34]=1
        f[1]=f[0].copy();f[1][f[4]>0]=0;f[1][f[3]>0]=255;f[2]=f[1].copy()
        self.assertEqual(inspect(*f,**ATTEST)["reason"],"GLYPH_CLIPPED_AT_IMAGE_EDGE")
    def test_alpha_owner_conflict(self):
        f=fixture();f[6][0,0]=1
        self.assertEqual(inspect(*f,**ATTEST)["reason"],"OWNER_ALPHA_DISAGREEMENT")
    def test_immutability(self):
        f=fixture(); before=[x.copy() for x in f];inspect(*f,**ATTEST)
        self.assertTrue(all(np.array_equal(a,b) for a,b in zip(f,before)))

if __name__=="__main__":unittest.main()

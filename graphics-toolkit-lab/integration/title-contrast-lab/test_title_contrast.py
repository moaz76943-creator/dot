import unittest
from title_contrast import *
W,H=100,100
def frame(rgb,pretext=True):return Frame(W,H,bytes(rgb)*(W*H),pretext)
SAFE=Rect(5,5,95,95);BOX=Rect(10,10,70,30)
def mask(rect=BOX):return bytes([255])*rect.area

class TitleContrast(unittest.TestCase):
    def test_white_title_white_background_fails(self):
        r=audit_title(frame((242,242,242)),Title(BOX,(255,255,255),glyph_mask=mask()),SAFE)
        self.assertEqual(r['status'],'FAIL');self.assertIn('SEVERE_TITLE_CONTRAST',r['issues']);self.assertEqual(r['low_fraction'],1)
    def test_white_title_dark_backplate_passes(self):
        a=Layer(BOX,(15,20,30),.95)
        r=audit_title(frame((242,242,242)),Title(BOX,(255,255,255),glyph_mask=mask(),backplate=a),SAFE)
        self.assertEqual(r['status'],'PASS_SAMPLED_GLYPH_CONTRAST');self.assertGreater(r['contrast_p10'],10)
    def test_transparent_backplate_not_misleading(self):
        r=audit_title(frame((240,240,240)),Title(BOX,(255,255,255),glyph_mask=mask(),backplate=Layer(BOX,(0,0,0),.10)),SAFE)
        self.assertEqual(r['status'],'FAIL')
    def test_hard_occlusion_and_critical_content(self):
        layer=Layer(Rect(30,10,45,30),(90,90,90),1)
        r=audit_title(frame((10,10,10)),Title(BOX,(255,255,255),glyph_mask=mask(),above=(layer,)),SAFE,[Rect(35,12,60,28)])
        self.assertIn('ABOVE_LAYER_HARD_OCCLUSION',r['issues']);self.assertIn('CRITICAL_CONTENT_OVERLAP',r['issues'])
    def test_bounds_only_hold_and_baked_frame_never_pass(self):
        r=audit_title(frame((10,10,10)),Title(BOX,(255,255,255)),SAFE)
        self.assertEqual(r['status'],'HOLD_NO_GLYPH_MASK')
        r=audit_title(frame((10,10,10),False),Title(BOX,(255,255,255),glyph_mask=mask()),SAFE)
        self.assertEqual(r['status'],'HOLD_PRETEXT_REQUIRED')
    def test_safe_zone_and_mask_validation(self):
        b=Rect(1,1,30,20)
        r=audit_title(frame((10,10,10)),Title(b,(255,255,255),glyph_mask=mask(b)),SAFE)
        self.assertIn('TITLE_SAFE_ZONE',r['issues'])
        with self.assertRaises(ValueError):Title(BOX,(255,255,255),glyph_mask=b'bad')
    def test_actual_glyph_mask_ignores_whitespace(self):
        data=bytearray(bytes((240,240,240))*(W*H))
        for y in range(10,30):
            for x in range(10,20):i=(y*W+x)*3;data[i:i+3]=bytes((15,15,15))
        m=bytes(255 if i%BOX.width<10 else 0 for i in range(BOX.area))
        f=Frame(W,H,bytes(data))
        self.assertEqual(audit_title(f,Title(BOX,(255,255,255),glyph_mask=m),SAFE)['status'],'PASS_SAMPLED_GLYPH_CONTRAST')
        self.assertEqual(audit_title(f,Title(BOX,(255,255,255)),SAFE)['status'],'FAIL')
    def test_proxy_risk_not_pass(self):
        r=encoded_adjacent_proxy(frame((235,235,235),False),[Rect(10,32,70,35)],(255,255,255))
        self.assertEqual(r['status'],'HOLD_PRETEXT_REQUIRED');self.assertEqual(r['risk'],'ADJACENT_LOW_CONTRAST')
    def test_known_wcag_pairs(self):
        self.assertAlmostEqual(ratio((0,0,0),(255,255,255)),21);self.assertAlmostEqual(ratio((255,255,255),(255,255,255)),1)
    def test_sample_sequence_fails_one_bad_and_rejects_missing(self):
        t=Title(BOX,(255,255,255),glyph_mask=mask())
        good=(0,frame((10,10,10)),t,SAFE,[])
        worse=(15,frame((240,240,240)),t,SAFE,[])
        self.assertEqual(audit_sample_set([0,15],[good,worse])['status'],'FAIL')
        self.assertEqual(audit_sample_set([0,15],[good])['status'],'HOLD_MISSING_OR_REORDERED_SAMPLE')
        self.assertEqual(audit_sample_set([0],[good])['status'],'PASS_SAMPLED_TITLE_SEQUENCE')
        with self.assertRaises(ValueError):audit_sample_set([0,0],[good,good])
if __name__=='__main__':unittest.main()

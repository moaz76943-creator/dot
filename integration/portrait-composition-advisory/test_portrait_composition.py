import copy
import unittest
from portrait_composition import inspect,union_area,CompositionError

SAFE=[500,400,9500,8400]

def fixture():
    return dict(frame=0,subjects=[dict(id="hero",role="hero",box=[1800,1000,8200,7500])],
                features=[dict(id="detail",subject_id="hero",box=[4200,3000,6100,5500])],
                focal_id="detail",layout="single_hero",negative_space="none")

def got(f):return inspect([f],safe_zone=SAFE)["samples"][0]

class Tests(unittest.TestCase):
    def test_large_hero_feature(self):
        f=fixture();r=got(f)
        self.assertAlmostEqual(r["hero_union_fraction"],.416);self.assertEqual(r["advisories"],[])
        q=inspect([f],safe_zone=SAFE)
        self.assertFalse(q["production_ready"]);self.assertFalse(q["semantic_approval"]);self.assertEqual(q["visible_contrast"],"UNKNOWN_NO_PIXEL_EVIDENCE")
    def test_tiny_hero(self):
        f=fixture();f["subjects"][0]["box"]=[4200,3000,5100,4200];f["features"]=[];f["focal_id"]="hero"
        r=got(f);self.assertIn("LOW_DECLARED_HERO_UNION_OCCUPANCY",r["advisories"]);self.assertIn("SMALL_INDIVIDUAL_HERO:hero",r["advisories"])
    def test_tiny_feature_despite_big_hero(self):
        f=fixture();f["features"][0]["box"]=[4200,3000,4300,3100]
        self.assertIn("SMALL_ESSENTIAL_FEATURE:detail",got(f)["advisories"])
    def test_union_overlap_no_double_count(self):
        self.assertEqual(union_area([(0,0,100,100),(50,50,150,150)]),17500)
        f=fixture();f["layout"]="multi_hero_comparison";f["subjects"]=[dict(id="hero",role="hero",box=[1000,1000,6000,8000]),dict(id="second",role="hero",box=[4000,1000,9000,8000])]
        f["features"][0]["box"]=[4200,3000,5900,5500];r=got(f); self.assertAlmostEqual(r["hero_union_fraction"],.56)
    def test_context_does_not_inflate_hero(self):
        f=fixture();f["subjects"].append(dict(id="background",role="context",box=[0,0,10000,10000]))
        r=got(f);self.assertEqual(r["all_subject_union_fraction"],1);self.assertAlmostEqual(r["hero_union_fraction"],.416)
    def test_headroom_not_hidden_by_declared_role(self):
        f=fixture();f["subjects"][0]["box"]=[1800,3900,8200,7500];f["features"][0]["box"]=[4200,4200,6100,5500]
        self.assertIn("EXCESS_EMPTY_HEADROOM_REVIEW",got(f)["advisories"])
        f["negative_space"]="planned_reveal"
        self.assertIn("DECLARED_HEADROOM_REVIEW",got(f)["advisories"])
    def test_edge_clipping(self):
        f=fixture();f["subjects"][0]["box"]=[-2000,1000,8200,7500];f["features"][0]["box"]=[-100,3000,600,5500]
        r=got(f);self.assertIn("HERO_EDGE_CLIPPING:hero",r["advisories"]);self.assertIn("ESSENTIAL_FEATURE_EDGE_CLIPPING:detail",r["advisories"])
    def test_feature_outside_safe_but_on_frame(self):
        f=fixture();f["subjects"][0]["box"]=[1800,1000,8200,9900];f["features"][0]["box"]=[4200,8200,6100,9200]
        r=got(f);self.assertIn("ESSENTIAL_FEATURE_OUTSIDE_DECLARED_SAFE_ZONE:detail",r["advisories"]);self.assertIn("FOCAL_OUTSIDE_DECLARED_SAFE_ZONE",r["advisories"])
    def test_missing_focal(self):
        f=fixture();f["focal_id"]=None
        self.assertIn("UNKNOWN_NARRATIVE_FOCAL_REGION",got(f)["advisories"])
    def test_invalid_focal_context(self):
        f=fixture();f["subjects"].append(dict(id="room",role="context",box=[0,0,10000,10000]));f["focal_id"]="room"
        with self.assertRaises(CompositionError):got(f)
    def test_feature_not_in_parent(self):
        f=fixture();f["features"][0]["box"]=[0,0,500,500]
        with self.assertRaises(CompositionError):got(f)
    def test_layout_conflict(self):
        f=fixture();f["layout"]="multi_hero_comparison"
        with self.assertRaises(CompositionError):got(f)
    def test_duplicate_ids(self):
        f=fixture();f["features"][0]["id"]="hero"
        with self.assertRaises(CompositionError):got(f)
    def test_invalid_box(self):
        for bad in ([0,0,1,0],[True,0,1,1],[0.,0,1,1],[-20000,0,1,1]):
            f=fixture();f["subjects"][0]["box"]=bad
            with self.assertRaises(CompositionError):got(f)
    def test_strict_native_frame_order(self):
        f=fixture()
        with self.assertRaises(CompositionError):inspect([f,copy.deepcopy(f)],safe_zone=SAFE)
        g=copy.deepcopy(f);g["frame"]=12
        self.assertEqual(len(inspect([f,g],safe_zone=SAFE)["samples"]),2)
    def test_input_immutability(self):
        f=fixture();b=copy.deepcopy(f);got(f);self.assertEqual(b,f)

if __name__=="__main__":unittest.main()

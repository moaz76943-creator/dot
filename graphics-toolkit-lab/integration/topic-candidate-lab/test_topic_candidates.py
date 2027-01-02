import unittest
from topic_candidates import Index,Topic,build_index,retrieve,normalize,exact_title_baseline

FIXTURE=[
 Topic("C029",("كيف تمنع المياه روائح شبكة الصرف","P-trap water seal blocks drain odors")),
 Topic("S-oven-loss",("oven heat loss door opening","هدر حرارة الفرن عند فتح الباب")),
 Topic("S-oven-preheat",("oven preheat before baking","تسخين الفرن مسبقا قبل الخبز")),
 Topic("S-dryer-sensor",("dryer sensor ends drying cycle","حساس رطوبة النشافة")),
 Topic("S-washer-vibration",("washing machine vibration wet towels","اهتزاز الغسالة في العصر")),
 Topic("S-storage",("vacuum bag towel storage space","تخزين المناشف بكيس تفريغ الهواء")),
 Topic("S-cleaning",("clean towels washing detergent","تنظيف المناشف ومسحوق الغسيل")),
 Topic("S-dry-trap",("dry floor drain sewer smell","جفاف مصرف أرضي ورائحة الصرف")),
 Topic("S-grease",("cooking grease pipe clog","انسداد الأنابيب بدهون الطبخ")),
 Topic("S-window",("window heat loss insulation","فقد الحرارة من النافذة")),
 Topic("S-pan",("induction pan magnetic base","قاعدة طنجرة الحث المغناطيسي")),
]

class TestTopic(unittest.TestCase):
 def setUp(self): self.i=build_index(FIXTURE)
 def ids(self,q,concept_id=None):return [x["id"] for x in retrieve(self.i,q,concept_id)["candidates"]]
 def test_stable_id_first(self):
  r=retrieve(self.i,("oven heat loss",),"C029");self.assertEqual(r["candidates"][0]["reason"],"exact_stable_concept_id");self.assertEqual(r["status"],"HOLD_PRIVATE_IN_FLIGHT_UNKNOWN")
 def test_orthography(self):
  self.assertEqual(normalize("إِنْسِداد الأَنابِيب"),normalize("انسداد الانابيب"))
 def test_oven_near(self):
  self.assertEqual(self.ids(("oven heat loss when door opens",))[0],"S-oven-loss");self.assertNotIn("S-oven-loss",exact_title_baseline(self.i,("oven heat loss when door opens",)))
 def test_trap_alias(self):
  self.assertEqual(self.ids(("P trap water seal blocks drain odours",))[0],"C029")
 def test_distinct_neighbors(self):
  self.assertEqual(self.ids(("dryer moisture sensor ends cycle",))[0],"S-dryer-sensor");self.assertNotEqual(self.ids(("oven preheat before baking",))[0],"S-oven-loss")
  self.assertEqual(self.ids(("vacuum bag towel storage",))[0],"S-storage");self.assertNotEqual(self.ids(("clean towels washing detergent",))[0],"S-storage")
 def test_synthetic_capacity(self):
  q=retrieve(self.i,("oven heat loss",));self.assertLessEqual(len(q["candidates"]),5);self.assertEqual(q["decision"],"CANDIDATES_ONLY")
 def test_no_translation_inference(self):
  self.assertEqual(self.ids(("frigorifico congelacion",)),[])
 def test_bad_input(self):
  for aliases in [(),(" "*200,),("a",),("x"*181,),["door"]]:
   with self.assertRaises(ValueError):retrieve(self.i,aliases)
  with self.assertRaises(ValueError):build_index([FIXTURE[0],FIXTURE[0]])
 def test_forged_index(self):
  for i in [Index((("ok",("x"*1000,)),)), Index((("bad id",("ok",)),)), Index((("ok",["ok"]),))]:
   with self.assertRaises(ValueError):retrieve(i,("oven",))
 def test_duplicate_index_and_pair_budget(self):
  with self.assertRaises(ValueError):retrieve(Index((("same",("oven",)),("same",("oven",)))),("oven",))
  heavy=Index(tuple((f"R-{i}",tuple(f"artifact {j}" for j in range(8))) for i in range(800)))
  with self.assertRaisesRegex(ValueError,"work budget"):retrieve(heavy,tuple(f"phrase {j}" for j in range(8)))
 def test_deterministic(self):
  q=("oven heat loss when door opens",)
  self.assertEqual(retrieve(self.i,q),retrieve(build_index(list(reversed(FIXTURE))),q))
if __name__=="__main__":unittest.main()

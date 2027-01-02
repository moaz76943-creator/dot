"""Fixed synthetic retrieval evidence; no network, database, or real reservation."""
import hashlib,json,statistics,time
from pathlib import Path
from topic_candidates import Topic,build_index,retrieve,exact_title_baseline
from test_topic_candidates import FIXTURE
QUERIES=[
 ("oven heat loss when door opens","S-oven-loss"),
 ("oven preheating before baking","S-oven-preheat"),
 ("P trap water seal blocks drain odours","C029"),
 ("dryer moisture sensor ends cycle","S-dryer-sensor"),
 ("washing machine wet towel vibration","S-washer-vibration"),
 ("vacuum bag towel storage","S-storage"),
 ("clean towels with washing detergent","S-cleaning"),
 ("كيف تمنع المياه روائح شبكة الصرف","C029"),
 ("تسخين الفرن مسبقاً قبل الخبز","S-oven-preheat"),
 ("تخزين المناشف بكيس الهواء","S-storage"),
 ("إِنسِداد الأنابيب بدهون الطّبخ","S-grease"),
 ("cooking grease clogs pipe","S-grease"),
 ("window insulation reduces heat loss","S-window"),
 ("induction pan magnetic bottom","S-pan"),
 ("dry floor drain smells","S-dry-trap"),
 # Negative concepts: some lexical overlap is intentionally not sufficient.
 ("oven temperature calibration",None),
 ("drain cover cleaning",None),
 ("towel storage drying rack",None),
 ("recycling glass bottles",None),
 ("frigorifico congelacion",None)
]
# Synthetic unrelated distractors expand corpus to same order as 108 allocation.
topics=FIXTURE+[Topic(f"F-{i:03}",(f"fixture artifact serial {i:03}",)) for i in range(97)]
idx=build_index(topics)
def assess(fn):
 rows=[];tp=fp=fn_=0;rank1=0
 for title,expected in QUERIES:
  found=fn((title,))
  hit=expected is not None and expected in found
  tp+=int(hit);fp+=len(found)-int(hit);fn_+=int(expected is not None and not hit)
  rank1+=int(expected is not None and bool(found) and found[0]==expected)
  rows.append({"query":title,"expected":expected,"returned":found,"hit":hit})
 return {"micro_precision_at5":tp/(tp+fp) if tp+fp else None,
         "micro_recall_at5":tp/(tp+fn_) if tp+fn_ else None,
         "top1_positive_hits":rank1,"tp":tp,"fp":fp,"fn":fn_,"rows":rows}
fuzzy=lambda q:[x["id"] for x in retrieve(idx,q)["candidates"]]
exact=lambda q:exact_title_baseline(idx,q)[:5]
def timing(fn):
 vals=[]
 for _ in range(5):
  t=time.perf_counter_ns()
  for title,_ in QUERIES:fn((title,))
  vals.append((time.perf_counter_ns()-t)/1e6)
 return {"batch_queries":len(QUERIES),"repeats":5,"observed_ms":vals,"median_ms_per_query":statistics.median(vals)/len(QUERIES)}
out={"classification":"SYNTHETIC_ONLY_CANDIDATE_RETRIEVAL","topics":len(topics),
 "positive_queries":sum(x is not None for _,x in QUERIES),"negative_queries":sum(x is None for _,x in QUERIES),
 "candidate_at5":assess(fuzzy),"normalized_exact_at5":assess(exact),
 "candidate_timing":timing(fuzzy),"exact_timing":timing(exact),
 "source_sha256":{q:hashlib.sha256(Path(__file__).with_name(q).read_bytes()).hexdigest() for q in ["topic_candidates.py","test_topic_candidates.py","benchmark.py"]},
 "limitations":"Hand-designed synthetic aliases/queries, small correlated corpus, mostly easy unrelated distractors, no private state or real semantic label set. Precision counts every returned alternative candidate as false when not same concept. No production confidence, automatic decisions, multilingual translation or observed time saved."}
print(json.dumps(out,ensure_ascii=False,indent=2))

"""Bounded original offline candidate retrieval; never reserve/approve/merge."""
from __future__ import annotations
import dataclasses
import re
import unicodedata
from difflib import SequenceMatcher

MAX_TOPICS = 5000
MAX_ALIASES = 8
MAX_TEXT = 180
MAX_PAIR_COMPARISONS = 50_000
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,79}$")
AR = {ord(a):b for a,b in zip("أإآٱىؤئـ","اااايوي ")}
STOP = frozenset("the a an why how does do is are can your you our to of in on for and this that what we".split() +
                 "ليش لماذا كيف ما هل هو هي هذا هذه من في الى على عن و او".split())
# Deliberately tiny lexical variants, not a bilingual translation dictionary.
VAR = {"odour":"odor","odours":"odor","odors":"odor","pipes":"pipe",
       "sinks":"sink","drains":"drain","sensors":"sensor","heating":"heat",
       "preheating":"preheat","washing":"wash","washers":"washer","clogs":"clog"}

def normalize(value: str) -> str:
    if type(value) is not str or not 1 <= len(value) <= MAX_TEXT:
        raise ValueError("invalid bounded title")
    # Remove combining marks after NFKD then fold Arabic orthographic variants.
    x=unicodedata.normalize("NFKD",value.casefold()).translate(AR)
    x="".join(c for c in x if not unicodedata.combining(c))
    x=re.sub(r"[^\w\s]", " ", x, flags=re.UNICODE).replace("_"," ")
    toks=[VAR.get(t,t) for t in x.split() if t not in STOP]
    if not toks:
        raise ValueError("empty normalized title")
    return " ".join(toks)

def validate_id(value: str) -> str:
    if type(value) is not str or not ID_RE.fullmatch(value):
        raise ValueError("invalid topic ID")
    return value

@dataclasses.dataclass(frozen=True)
class Topic:
    concept_id: str
    aliases: tuple[str,...]

@dataclasses.dataclass(frozen=True)
class Index:
    topics: tuple[tuple[str,tuple[str,...]],...]

def build_index(topics: list[Topic]) -> Index:
    if type(topics) is not list or not 1 <= len(topics) <= MAX_TOPICS:
        raise ValueError("invalid topic count")
    seen=set();out=[]
    for topic in topics:
        if type(topic) is not Topic: raise ValueError("invalid record")
        key=validate_id(topic.concept_id)
        if key in seen: raise ValueError("duplicate concept ID")
        seen.add(key)
        a=topic.aliases
        if type(a) is not tuple or not 1<=len(a)<=MAX_ALIASES:
            raise ValueError("invalid alias count")
        out.append((key,tuple(dict.fromkeys(normalize(q) for q in a))))
    return Index(tuple(sorted(out)))

def score(a,b):
    if a==b:
        return (1., "normalized_alias_exact")
    # No cross-language conversion. A mixed script overlap is just lexical evidence.
    at=set(a.split());bt=set(b.split());same=at&bt
    if not same:
        return (0., "none")
    union=at|bt
    j=len(same)/len(union)
    # Character score only when lexical overlap exists (avoids arbitrary similar strings).
    c=SequenceMatcher(None,a,b,autojunk=False).ratio()
    q=0.75*j+0.25*c
    # Single shared generic word should not imply duplicate; require stronger overlap.
    if len(same)==1 and max(len(at),len(bt))>=3: q*=0.7
    return (q, "lexical_overlap:"+",".join(sorted(same)))

def retrieve(index: Index, aliases: tuple[str,...], concept_id: str|None=None)->dict:
    if type(index) is not Index or type(index.topics) is not tuple or not 1<=len(index.topics)<=MAX_TOPICS:
        raise ValueError("invalid index")
    if concept_id is not None: validate_id(concept_id)
    if type(aliases) is not tuple or not 1<=len(aliases)<=MAX_ALIASES:
        raise ValueError("invalid query aliases")
    q=tuple(dict.fromkeys(normalize(x) for x in aliases))
    found=[]; seen=set(); pairs=0
    for row in index.topics:
        if type(row) is not tuple or len(row)!=2: raise ValueError("invalid indexed record")
        tid,variants=row
        validate_id(tid)
        if tid in seen: raise ValueError("duplicate indexed concept ID")
        seen.add(tid)
        if type(variants) is not tuple or not 1<=len(variants)<=MAX_ALIASES or any(type(v) is not str or not 1<=len(v)<=MAX_TEXT*4 for v in variants):
            raise ValueError("invalid indexed aliases")
        pairs += len(q)*len(variants)
        if pairs > MAX_PAIR_COMPARISONS: raise ValueError("similarity work budget exceeded")
        if tid==concept_id:
            found.append((2.,tid,"exact_stable_concept_id"));continue
        best=(0.,"none")
        for a in q:
            for b in variants:
                best=max(best,score(a,b))
        if best[0] >= .15: found.append((best[0],tid,best[1]))
    found.sort(key=lambda t:(-t[0],t[1]))
    return {"status":"HOLD_PRIVATE_IN_FLIGHT_UNKNOWN","decision":"CANDIDATES_ONLY",
            "candidates":[{"id":tid,"score":round(v,4),"reason":reason} for v,tid,reason in found[:5]]}

def exact_title_baseline(index:Index, aliases:tuple[str,...],concept_id=None)->list[str]:
    q=set(normalize(x) for x in aliases)
    return [tid for tid,v in index.topics if tid==concept_id or q.intersection(v)]

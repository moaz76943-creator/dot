"""Opt-in same-model diagnostic only; never repairs timestamps or qualifies audio."""
import math
import re
import sys
from fractions import Fraction
from types import CodeType

MAX_ROWS = 4096
MAX_PAIRS = 65536
MAX_TOKEN = 1_000_000
MAX_SAMPLE = 16000 * 3600
MAX_TEXT = 256

class InvalidEvidence(ValueError):
    pass

def need(condition, reason):
    if not condition:
        raise InvalidEvidence(reason)

def uint(value, maximum=MAX_SAMPLE):
    need(type(value) is int and 0 <= value <= maximum, "invalid integer")
    return value

def finite(value):
    need(type(value) in (int, float) and math.isfinite(value), "invalid number")
    return value

def sequence(value, limit):
    need(type(value) in (list, tuple) and len(value) <= limit, "invalid sequence")
    return value

def digest(value):
    need(type(value) is str and re.fullmatch("[0-9a-f]{64}",value) is not None, "invalid digest")
    return value

def word(value):
    need(type(value) is str and 0 < len(value) <= MAX_TEXT, "invalid word")
    return value

def grid_group(tokens, pairs, probabilities, official, *, sample_rate, ticks_per_second,
               offset_samples, input_samples):
    """Reconstruct exact integer grid only after agreement with observed official rows."""
    sr=uint(sample_rate,192000)
    tps=uint(ticks_per_second,1000)
    need(sr>0 and tps>0 and sr%tps==0,"non-integral model grid")
    n=uint(input_samples)
    offset=uint(offset_samples,n)
    step=sr//tps
    tokens=[uint(v,MAX_TOKEN) for v in sequence(tokens,MAX_ROWS)]
    path=[]
    for pair in sequence(pairs,MAX_PAIRS):
        need(len(sequence(pair,2))==2,"invalid pair")
        a,b=uint(pair[0],MAX_ROWS),uint(pair[1])
        need(a<=len(tokens) and offset+b*step<=n,"path outside input")
        if path:
            p,q=path[-1]
            need(p<=a<=p+1 and q<=b and (p,q)!=(a,b),"invalid path order")
        path.append((a,b))
    need(tokens and path and path[0][0]==0 and path[-1][0]==len(tokens),"incomplete path")
    probs=[finite(v) for v in sequence(probabilities,MAX_ROWS)]
    need(len(probs)==len(tokens) and all(0<=v<=1 for v in probs),"invalid lexical probabilities")
    indices=[path[0][1]]+[b for (p,_),(a,b) in zip(path,path[1:]) if p!=a]
    need(len(indices)==len(tokens)+1,"invalid token jump count")
    rows=[]; cursor=0
    for r in sequence(official,MAX_ROWS):
        need(type(r) is dict and set(r)>={"word","tokens","start","end","probability"},"invalid official row")
        ids=[uint(v,MAX_TOKEN) for v in sequence(r["tokens"],MAX_ROWS)]
        end=cursor+len(ids)
        need(ids and end<=len(tokens) and tokens[cursor:end]==ids,"token mapping mismatch")
        a,b=indices[cursor],indices[end]
        s,e=finite(r["start"]),finite(r["end"])
        need(abs(s-a/tps)<=1e-10 and abs(e-b/tps)<=1e-10,"official grid disagreement")
        prob=finite(r["probability"])
        need(0<=prob<=1,"invalid row probability")
        rows.append({"word":word(r["word"]),"token_range":[cursor,end],
                     "raw_grid_indices":[a,b],"global_model_grid_samples":[offset+a*step,offset+b*step],
                     "official_pre_seconds":[s,e],"lexical_probability":prob})
        cursor=end
    need(cursor==len(tokens),"incomplete row coverage")
    return {"sample_rate":sr,"ticks_per_second":tps,"offset_samples":offset,
            "recognized_token_ids":tokens,"raw_pairs":path,"raw_lexical_probabilities":probs,
            "rows":rows}

def classify(groups, final_rows, *, sample_rate, input_samples):
    """Exact atom-order comparison only. Punctuation merges => unmatched HOLD."""
    sr=uint(sample_rate,192000); n=uint(input_samples)
    need(sr>0,"invalid rate")
    raw=[]
    for g in sequence(groups,MAX_ROWS):
        need(type(g) is dict and g["sample_rate"]==sr,"group rate mismatch")
        raw.extend(sequence(g["rows"],MAX_ROWS))
        need(len(raw)<=MAX_ROWS,"row budget exceeded")
    final=[]
    for r in sequence(final_rows,MAX_ROWS):
        need(type(r) is dict and set(r)>={"word","start","end"},"invalid final row")
        a,b=Fraction(str(finite(r["start"])))*sr,Fraction(str(finite(r["end"])))*sr
        need(0<=a<=b<=n,"final row outside input")
        final.append((word(r["word"]),a,b))
    if not raw or [r["word"] for r in raw]!=[r[0] for r in final]:
        return {"status":"HOLD_ATOM_MAPPING_UNPROVEN","rows":[],"qualification":False}
    matches=[]
    for r,(_,a,b) in zip(raw,final):
        p,q=r["global_model_grid_samples"]
        uint(p,n);uint(q,n);need(p<=q,"invalid raw span")
        label=("RAW_ZERO_FINAL_ZERO" if a==b else "RAW_ZERO_FINAL_POSITIVE") if p==q else (
            "RAW_POSITIVE_FINAL_ZERO" if a==b else "RAW_POSITIVE_FINAL_POSITIVE")
        matches.append({"word":r["word"],"raw_grid_samples":[p,q],
                        "final_reported_samples_rational":[[a.numerator,a.denominator],[b.numerator,b.denominator]],
                        "classification":label})
    return {"status":"DIAGNOSTIC_ONLY","rows":matches,"qualification":False}

class Observer:
    """Scoped current-thread CPython profile, no library modifications or inference calls.

    Caller supplies trusted exact code objects, actual model object and bounded input provenance.
    Requires the audited faster-whisper locals contract; versions with changed locals HOLD.
    """
    def __init__(self, model, align_code, caller_code, *, input_sha256, input_samples,
                 runtime_sha256, model_sha256, max_calls=8):
        need(type(align_code) is CodeType and type(caller_code) is CodeType and align_code is not caller_code,
             "invalid code identity")
        self.model=model;self.align=align_code;self.caller=caller_code
        self.meta={"input_sha256":digest(input_sha256),"input_samples":uint(input_samples),
                   "runtime_sha256":digest(runtime_sha256),"model_sha256":digest(model_sha256)}
        self.max_calls=uint(max_calls,16);need(self.max_calls>0,"invalid call budget")
        self.groups=[];self.errors=[];self.calls=0;self.finished=False;self.active=False
        self.pairs=0;self.rows=0
    def __enter__(self):
        need(not self.active and not self.finished and sys.getprofile() is None,"profile already active or reused")
        sys.setprofile(self._observe);self.active=True
        return self
    def __exit__(self, kind, value, trace):
        sys.setprofile(None);self.active=False;self.finished=True
        if kind is not None:self.errors.append("caller_exception")
        return False
    def _observe(self, frame,event,arg):
        if event!="return" or frame.f_code is not self.align:return
        try:
            self.calls+=1
            need(self.calls<=self.max_calls,"call budget exceeded")
            loc=frame.f_locals;caller=frame.f_back
            need(caller is not None and caller.f_code is self.caller and loc["self"] is self.model,
                 "unexpected caller/model")
            results=sequence(loc["results"],MAX_ROWS); texts=sequence(loc["text_tokens"],MAX_ROWS)
            returned=sequence(arg,MAX_ROWS); segments=sequence(caller.f_locals["segments"],MAX_ROWS)
            need(len(results)==len(texts)==len(returned)==len(segments),"group count mismatch")
            sr=uint(self.model.feature_extractor.sampling_rate,192000)
            fps=uint(self.model.frames_per_second,1000)
            tps=uint(self.model.tokens_per_second,1000)
            need(fps>0 and sr%fps==0,"non-integral offset grid")
            for result,tokens,official,segs in zip(results,texts,returned,segments):
                need(sequence(segs,MAX_ROWS),"missing segment")
                pairs=sequence(result.alignments,MAX_PAIRS)
                self.pairs+=len(pairs); self.rows+=len(sequence(official,MAX_ROWS))
                need(self.pairs<=MAX_PAIRS and self.rows<=MAX_ROWS,"total evidence budget exceeded")
                self.groups.append(grid_group(tokens,pairs,result.text_token_probs,official,
                    sample_rate=sr,ticks_per_second=tps,offset_samples=uint(segs[0]["seek"])*(sr//fps),
                    input_samples=self.meta["input_samples"]))
        except Exception as exc:
            # No private paths, locals, or transcript in errors. Never allow partial proof.
            if len(self.errors)<16:self.errors.append(type(exc).__name__)
    def receipt(self):
        need(self.finished and not self.active,"observer not closed")
        ok=bool(self.groups) and not self.errors
        return {**self.meta,"status":"CAPTURED_DIAGNOSTIC_ONLY" if ok else "HOLD_INCOMPLETE",
                "qualification":False,"independent_alignment":False,"calls":self.calls,
                "errors":list(self.errors),"groups":self.groups if ok else []}

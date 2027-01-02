"""Representative synthetic QA receipts only. No project or user records."""
import json,hashlib,platform,time
from pathlib import Path
from evidence_packet import canonical,pack,unpack
def sha(s):return hashlib.sha256(s).hexdigest()
rows=[]
for i in range(1000):
    status=("PASS","FAIL","HOLD","PASS","PASS")[i%5]
    r={"id":f"synthetic-reel-{i//20:03d}:shot-{i%20:02d}",
       "stage":"native_frame_review","status":status,"runtime_sha256":sha(b"synthetic-runtime-pin"),
       "input_sha256":sha(f"synthetic-input-{i//20}".encode()),"record_sha256":sha(f"synthetic-row-{i}".encode()),
       "review_scope":"mechanical-only; production authorization is separate",
       "gate_version":"dot-synthetic-gate-v1","fps":30,"size":[540,960],
       "metrics":{"frame_count":60,"duration_seconds":2.0,"mean_motion":round((i%19)*0.013,4)},
       "reasons":([{"code":"CAPTURE_FRAME_DRIFT","detail":"requested frame differs from post-draw state","severity":"fatal"}] if status=="FAIL"
                  else [{"code":"SOURCE_UNVERIFIED","detail":"hold pending independent source review","severity":"hold"}] if status=="HOLD" else []),
       "source":{"kind":"synthetic","verified":True,"evidence_key":f"fixture/{i//20:03d}"}}
    # Mixed schemas, explicit null and absence are distinct.
    if i%7==0:r["extra"]={"notes":"بيانات اصطناعية","observed":None}
    rows.append(r)
source=canonical(rows);original=sha(source)
t=time.perf_counter();packet=pack(source);encode=time.perf_counter()-t
t=time.perf_counter();back=unpack(packet,original);decode=time.perf_counter()-t
assert back==source and sha(back)==original and json.loads(back)==rows
assert pack(source)==packet
counts={s:sum(r["status"]==s for r in rows) for s in ("PASS","FAIL","HOLD")}
assert counts=={"PASS":600,"FAIL":200,"HOLD":200}
proof={"status":"PASS_SYNTHETIC_REVERSIBLE_ONLY","python":platform.python_version(),"rows":len(rows),"status_counts":counts,"source_bytes":len(source),"packet_bytes":len(packet),"saved_bytes":len(source)-len(packet),"saved_fraction":1-len(packet)/len(source),"encode_seconds":encode,"decode_seconds":decode,"source_sha256":original,"restored_sha256":sha(back),"packet_sha256":sha(packet),"exact_round_trip":True,"second_encode_identical":True,"scope":"1000 original synthetic receipts, not token count nor production performance","limits":"canonical source bytes, not original whitespace"}
Path("BENCHMARK.json").write_text(json.dumps(proof,indent=2)+"\n")
print(json.dumps(proof,indent=2))

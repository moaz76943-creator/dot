"""Actual synthetic contention/crash observations; no production operations."""
import json
import shutil
from atomic_fixture import Fixture, ADMISSION_SHA
from test_atomic_fixture import contention,crashed

out={"scope":"SYNTHETIC_PRIVATE_CAS_ONLY","admission_sha256":ADMISSION_SHA,
     "real_jobs_dispatched":0,"publication_authorized":False,"production_ready":False}
for name,fn in (("contention",contention),("before_replace",lambda f:crashed(f,"before_replace")),
                ("after_commit",lambda f:crashed(f,"after_commit"))):
    f=Fixture.create()
    try:out[name]=fn(f)
    finally:shutil.rmtree(f.root)
print(json.dumps(out,indent=2,sort_keys=True))

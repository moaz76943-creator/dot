"""Read-only verification of the frozen camera pilot source lock; never render."""
import hashlib
import json
from pathlib import Path
import stat

ROOT=Path(__file__).resolve().parents[2]
# Fixed original stage provenance captured in evidence.json. Do not resolve arbitrary
# paths from received metadata; compare it against these exact names/hashes.
LOCK={
    "core/src/studio.mjs":"654bb5c11b2dcb619edee076a4bec68d5b02946f6e2c06205af2872b80d07d22",
    "core/src/timing.mjs":"bf51ea3b25db5e366fc9459238250bd316f20f2414226c1b6b72c28f64992fb4",
    "core/glass-realism-lab/glass.mjs":"df5d5e43e173264110da425f2ced21e5e16f69858d85b2ad3e3bd72703233346",
    "core/material-surface-lab/products.mjs":"8fb10bb6ba8d10ad0561d5300adea4500eebf96d83b6622bf9c4b1b3174cc8cc",
    "core/material-surface-lab/surface.mjs":"790ef61bdbe58a7199948a407e1be92335044a9a703b0a43c057eafa9f74e4a6",
    "core/material-surface-lab/corrected-surface.mjs":"4f6db09605bf38afee71dbc0fcbff16a53e6e78565f24a61d8dbb8961819f67a",
    "core/material-surface-lab/refined-surface.mjs":"8e6fdb0fd264f07dc9248ac7971eeed4fd0860e90bd44da2f0f9a5d5744c2425",
    "core/material-surface-lab/framing.mjs":"2ceb75c151d0d62e03073a6e64b14f3d78bd4a7b0a9ce3492e39e7fdf8ac4dfe",
    "core/pbr-studio-lab/presets.mjs":"79172702cb44dbe2a8bd1500a605112a639b2c366fa8f990f3a8f264df3cec38",
    "core/camera-lab/camera.mjs":"cf8624aa36dde0fb231aede4d37a558ee4da0866eb4fbad8a47506b19df8bf2c",
    "core/camera-visual-lab/adapter.mjs":"1eabb2914ab045e3380de34cc1a96abffdb8d2a3e5fee74dcf882e743f2cf83b",
    "core/composition-lab/composition.mjs":"9a6e3700119da87ef1382ddbe4b10063c7b482d7c4c1844d6bb5873646d1b4cc",
    "vendor/sources/three/build/three.module.js":"61134198639a10885daf893fb29669ca26386e2a4cde76e8399f51e329f741f2",
    "vendor/sources/three/build/three.core.js":"368dc78835287709a48939e8eb9a7a61d0732098bdf916e56840d458aae9ccf3",
}
ENTRY="f9151fae87fbccb3674493f97ae3ed512bd7d7aba8df26c425f454b6d048a1eb"
EVIDENCE="82418777596cc7375a54258cc4bf4bbdadb955a7f221fa6bcf95961de9ca9094"


def require(check,msg):
    if not check:raise ValueError(msg)


def read_fixed(relative):
    p=ROOT/relative
    require(p.resolve(strict=True)==p and stat.S_ISREG(p.lstat().st_mode),"nonregular frozen path")
    return p.read_bytes()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def verify():
    raw=read_fixed("integration/studio-camera-pilot/evidence.json")
    require(sha(raw)==EVIDENCE,"captured pilot evidence digest changed")
    recorded=json.loads(raw)
    rows=recorded["localSourceHashes"]
    require(type(rows) is list and len(rows)==len(LOCK)
            and all(type(r) is dict and set(r)=={"path","sha256"} for r in rows),
            "unexpected source-lock records")
    require({r["path"]:r["sha256"] for r in rows}==LOCK,"source-lock record changed")
    require(recorded["sourceHash"]==ENTRY,"original entrypoint lock changed")
    require(recorded["status"]=="PASS_CONTROLLED_THREE_STILL_COMPARISON_HOLD_PRODUCTION",
            "unexpected historical pilot status")
    actual={path:sha(read_fixed(path)) for path in LOCK}
    require(actual==LOCK,"actual locked source byte mismatch")
    require(sha(read_fixed("pbr-studio-demo.html"))==ENTRY,"actual original entrypoint changed")
    return {"status":"PASS_SOURCE_LOCK_DIGEST_ONLY","local_source_files":len(LOCK),
            "entrypoint_verified":True,"renderer_executed":False,"staged_temporary_source_replayed":False,
            "all_prior_capture_claims_revalidated":False}


if __name__=="__main__":
    print(json.dumps(verify(),indent=2))

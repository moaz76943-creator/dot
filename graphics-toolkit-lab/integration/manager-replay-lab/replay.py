"""Read-only manager replay of an existing exact reference; no dispatch (MIT)."""
from pathlib import Path
import hashlib
import json
import stat
import sys

LAB=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB/"integration/agent-handoff-lab"))
from handoff import artifact_manifest,digest,sha,Held

SOURCE_COMMIT="5e78f51a8851f723c7ca23572a35cebc38cbac23"
SOURCE_SUBTREE="studio/dot-reproduction/live-engine/dot-muse-repro-starter"
GOLDEN="evidence/oven-proof-A.mp4"
GOLDEN_SHA="b96a9ef691b9aeecfc96c49dbe0d325fed7209882668506df9fc4854fc87ae1b"
GOLDEN_BLOB="2edf973a288ce4821359638f0fa741276282b78e"
GOLDEN_BYTES=2243522
CURRENT_KEY="d0a2e7615b64c2f2c3119db7fafa14a1f29745ecd1b2a3650f5e0fe4eaf0085b"
OLD_KEY="7c4d781896b57c1ea43d6def9d039ca2ce28cedc3bf4a0afa5e5c3420434e41f"
V10_COMMIT="f5b43d26322d0ad1e3af06a20907d2d1b44316df"
PINS={
 "integration/live-studio-adapter/trusted-source-manifest.json":"a5096b43c8e6beb596414d3768bbd68f8e7cd9a0e903aa4203d7eb6eed3e3901",
 "integration/live-studio-adapter/hardened-reference-replay.json":"c30535804368be484804437dd1600116b8bffe069d8151d2242c8596cdb5054e",
 "integration/live-studio-adapter/benchmark.json":"a942006e5bbebf06e418a3c37d8bfd3ad4a6d6ca5208426e2dfebaf78841452c",
 "integration/release-clean-proof/f5b43d2-proof.json":"7d7d92192f92880963605965af33fbf66c4451983138727f90c24b9dd0cc6314",
 "integration/title-contrast-lab/evidence/c011-adjacent-proxy.json":"7ec9419b353e9f7a1d6956cb487c28c3f7e20c9122094232187188f07a35b540",
}

def need(ok,message):
    if not ok:raise Held(message)

def identity(data):
    return {"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest(),
            "git_blob":hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()}

def read_fixed(root,relative,max_bytes):
    # Only module-owned fixed paths called below. No caller/receipt paths used.
    root=root.absolute()
    p=root/relative
    need(root.resolve(strict=True)==root and p.resolve(strict=True)==p,
         "nonlocal or linked fixed input")
    need(stat.S_ISREG(p.lstat().st_mode) and p.stat().st_size<=max_bytes,
         "missing or oversized regular input")
    with p.open("rb") as f:data=f.read(max_bytes+1)
    need(len(data)<=max_bytes,"oversized input")
    return data

def pinned(relative):
    data=read_fixed(LAB,relative,1<<20)
    need(identity(data)["sha256"]==PINS[relative],"fixed evidence bytes changed")
    return json.loads(data)

def observed_reference():
    m=pinned("integration/live-studio-adapter/trusted-source-manifest.json")
    need(m["commit"]==SOURCE_COMMIT and m["subtree"]==SOURCE_SUBTREE,"source manifest identity")
    refs=[r for r in m["entries"] if r["path"]==GOLDEN]
    need(len(refs)==1 and refs[0]=={"blob":GOLDEN_BLOB,"mode":"100644","path":GOLDEN,
            "sha256":GOLDEN_SHA,"size":GOLDEN_BYTES},"golden not in exact source manifest")
    studio=LAB.parent/"dot-recovery"/SOURCE_SUBTREE
    raw=read_fixed(studio,GOLDEN,GOLDEN_BYTES)
    actual=identity(raw)
    need(actual=={"bytes":GOLDEN_BYTES,"sha256":GOLDEN_SHA,"git_blob":GOLDEN_BLOB},
         "actual existing golden artifact digest mismatch")
    # The identity gate checks actual bytes, not supplied worker claims.
    return artifact_manifest([{"id":"oven-native-60","bytes":actual["bytes"],
                              "sha256":actual["sha256"]}]),actual

def replay(expected_input_key=CURRENT_KEY,requested_scope="candidate-review"):
    """No authenticated actor/lease input exists in these historical receipts.
    Never construct synthetic authority or convert archival evidence to a PASS.
    """
    blocked={"publish":False,"release_approved":False,"launch_authorized":False}
    try:
        sha(expected_input_key)
        need(requested_scope in ("reference","candidate-review"),"invalid requested scope")
        artifacts,actual=observed_reference()
        measured=pinned("integration/live-studio-adapter/hardened-reference-replay.json")
        old=pinned("integration/live-studio-adapter/benchmark.json")
        clean=pinned("integration/release-clean-proof/f5b43d2-proof.json")
        c011=pinned("integration/title-contrast-lab/evidence/c011-adjacent-proxy.json")
        need(measured["source_commit"]==SOURCE_COMMIT and measured["release_snapshot"]==V10_COMMIT
             and measured["whole_source_manifest_sha256"]==PINS["integration/live-studio-adapter/trusted-source-manifest.json"]
             and measured["actual_sha256"]==actual["sha256"] and measured["bytes"]==actual["bytes"]
             and measured["actual_studio_render_calls"]==1
             and measured["metadata"]=={"width":1080,"height":1920,"codec":"h264","pix_fmt":"yuv420p","frames":60,"fps":"30"}
             and measured["native_packet_order_exact"] is True and measured["native_decoded_frame_order_exact"] is True
             and measured["scope"]=="REFERENCE_ONLY_NOT_A_REEL"
             and measured["production_ready"] is False and measured["publish"] is False,
             "historical measured receipt mismatch")
        need(measured["content_key"]==CURRENT_KEY and old["content_key"]==OLD_KEY
             and old["actual_sha256"]==actual["sha256"],"old/new recipe identity mismatch")
        need(clean["source_commit"]==V10_COMMIT and clean["source_files"]==505
             and clean["all_505_files_unchanged_after"] is True
             and clean["default"]["all_pass"] is True and clean["default"]["check_groups"]==53
             and clean["native"]["all_pass"] is True and clean["native"]["check_groups"]==54,
             "V10 source qualification mismatch")
        need(c011["status"]=="HOLD_PRETEXT_REQUIRED" and c011["samples"]
             and all(r["status"]=="HOLD_PRETEXT_REQUIRED" for r in c011["samples"]),
             "C011 diagnostic scope mismatch")
        need(measured["full_reel_gate"]=="HOLD_REFERENCE_DURATION"
             and measured["existing_engine_visual_gate"]["cold"]==measured["existing_engine_visual_gate"]["warm"]
             and measured["existing_engine_visual_gate"]["cold"]["pass"] is False,
             "reference QA mismatch")
        result={"status":"HOLD","requested_scope":requested_scope,**blocked,
                "source_commit":SOURCE_COMMIT,"release_snapshot":V10_COMMIT,
                "fixture":"oven-reference-60","artifact_manifest":artifacts,
                "manifest_sha256":digest(artifacts),"actual_artifact":actual,
                "actual_bytes_recomputed":True,"actual_artifact_kind":"EXISTING_GOLDEN_ONLY",
                "new_render_calls":0,"historical_receipt_scope":measured["scope"],
                "historical_packet_and_decoder_evidence":"PINNED_RECEIPT_ONLY_NOT_RERUN",
                "current_content_key":CURRENT_KEY,"expected_input_key":expected_input_key,
                "old_recipe_same_output":True,"old_content_key":OLD_KEY,
                "role_authority":{"producer":"NOT_AUTHENTICATED_BY_RECEIPT",
                                  "independent_media_verifier":"NOT_AUTHENTICATED_BY_RECEIPT",
                                  "manager":"NO_EXTERNAL_LEASE_OR_SIGNED_EVENT_JOURNAL",
                                  "v10_clean_auditor":"SOURCE_SNAPSHOT_CHECKS_ONLY_NOT_CREATIVE_MEDIA_QA"},
                "source_clean_checks":{"default":53,"native":54,"all_files_unchanged":True},
                "C011":{"status":c011["status"],"receipt_sha256":PINS["integration/title-contrast-lab/evidence/c011-adjacent-proxy.json"],
                        "encoded_preview_sha256_in_receipt":c011["source_sha256"],
                        "media_bytes_recomputed":False,"pretext_proof_missing":True},
                "missing_gate":["authenticated role separation","authoritative reservation/current lease",
                                "full production audio/caption/visual/policy QA"],
                "handoff_events_created":0,
                "identity_check":"PASS_MECHANICAL_EXISTING_GOLDEN_MATCH"}
        if expected_input_key!=CURRENT_KEY:
            return result|{"reason":"STALE_INPUT_KEY_DESPITE_IDENTICAL_OUTPUT","next":"manager obtains current valid key; no reuse"}
        if requested_scope=="candidate-review":
            return result|{"reason":"REFERENCE_IS_NOT_FULL_CANDIDATE_QA","next":"obtain actual full-duration media and independent QA under current authorized job"}
        return result|{"reason":"MISSING_AUTHENTICATED_ROLE_AND_LEDGER_EVIDENCE","next":"trusted manager supplies independently verified role/lease/receipts; do not invent events"}
    except (Held,OSError,ValueError,KeyError,TypeError) as exc:
        # Do not disclose local absolute paths or raw malformed content in result.
        return {"status":"HOLD","reason":"FIXED_INPUT_UNAVAILABLE_OR_IDENTITY_MISMATCH",**blocked}

if __name__=="__main__":
    print(json.dumps({"current_reference":replay(requested_scope="reference"),
                      "attempted_full_candidate":replay(),
                      "real_stale_input":replay(OLD_KEY)},indent=2))

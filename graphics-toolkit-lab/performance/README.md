# DOT Graphics Toolkit Lab — performance slice (2027-01-02)

Status: **LOCAL, TESTED FIXTURE ONLY**. It does not modify the active renderer, the app, Muse repositories, or publish. No additional software packages were installed. Tests use Python stdlib and the existing trusted FFmpeg/ffprobe binaries.

## Local inspection

Inspected `dot-reproduction/live-engine/automation/render_once.py`, `automation/reel_cycle.py`, `dot-studio-source/tools/givemotion/package/src/render.js`, and `tools/renderer-runtime/run.sh`:

* The existing renderer already hashes HTML and checks asset manifest SHA values; it already uses local locks, preview→full gates, ffprobe frame counts and strict motion QA. Keep them. Its cache is per job and uses HTML, assets manifest, frame and fps hashes, but not the full runtime/renderer/QA-rule digest. It cannot automatically deduplicate the same trusted shot between separate jobs.
* The existing Givemotion renderer already has multiple browser workers and an FFmpeg segment writer, with capture format selected by options. This is **not** an allegation that current production writes PNG intermediates; the PNG comparison below is a deliberately isolated alternate pipeline.
* A whole-reel HTML composition cannot be split at arbitrary boundaries without checking temporal state, transitions, physics, fonts, and camera continuity. Cache independent shots only if the source and layout are genuinely independent. Full vs preview must be different keys, as must renderer/format/fps/CRF changes.
* Browser/runtime installation, lock verification, and creative/motion QA are distinct stages. Do not skip existing sandbox or preflight checks. A cached video proves identical input bytes at the recorded configuration; it does not authorize scheduling or guarantee creative quality.

## Implemented capabilities

1. `shot_cache.py`: explicit, canonical SHA-256 dependency closure + runtime file list and FFmpeg binary versions/hashes; stage/geometry/codec/quality configuration; path traversal rejection; per-content-key flock; one writer per key even across projects sharing trusted cache; verified output SHA; exact ffprobe dimensions/frame counts/fps/codec/pixfmt; atomic temporary output/receipt; re-fingerprint before and after render to catch ordinary mutation. Corruption renders again, no trusted receipt on failure. Requires a caller-owned trusted callback; manifests cannot execute commands. Rejects incomplete closure declaration.
2. `raw_pipe.py`: fixed argv FFmpeg direct RGB24→H.264/yuv420p at explicit settings. Single encoding and filter thread; no PNG file burst, no arbitrary shell. For full output, 1080×1920/30fps/CRF18 is enforced. Does not replace browser capture or silently choose lower quality; intended only where uncompressed RGB is actually accessible. A renderer must deliver exact-size ordered frames.
3. `worker_budget`: conservative per-run heuristic (one browser slot per four available logical cores, maximum two, minus explicitly known occupied slots); not a global scheduler. In current live production use max_workers=1 when sharing resources. Parent queue/lock must be authoritative; do not start another worker just because the process receives an automation wake.
4. `test_performance.py`: actual encoding and exact frame validation. Fixture generated procedurally as raw RGB, with no protected third-party material or image generator. Six tests: corrupted cache recovery, asset/runtime invalidation, duplicate concurrent render suppression, input mutation during render, preflight/partial rejection, RGB→PNG baseline vs direct raw pipe (exact decoded and encoded output). Run `nice -n 15 python -m unittest -v test_performance.py`.

## Measured results

Read `benchmark.json` and `test-results.txt` for the actual measurements (not modeled). 108×192, 30fps, 30 frames, CRF18 medium H.264, one FFmpeg thread:

| metric | observed |
|---|---:|
| Direct pipe wall | 0.184 s |
| Lossless PNG intermediate path wall | 0.406 s |
| Ratio on this fixture | 2.20× |
| Intermediate PNG bytes eliminated | 1,761,707 |
| Final MP4 bytes each | 17,415 |
| Full MP4 hash equality / decoded pixel SHA equality | true / true |
| Cache miss (including repeated fingerprint) | 1.644 s |
| Cache hit (including repeated fingerprint and output hash) | 0.348 s |
| Fixture hit ratio | 4.72× |

Single measured sample, no statistical claim; CPU activity was deliberately low priority. Browser render is usually more expensive than these tests, and this fixture does not measure Chromium or 3D. RGB buffer overhead at 1080×1920×3×30 is ~187 MB/s before encoding; probe real IPC overhead first. Do not claim whole production speedup from these results.

## Safe integration proposal

* Stage 1: before integrating, freeze source files in an immutable render staging tree and runtime version/closure. Hash every local HTML, JS, CSS, texture, font, config, relevant shader and QA rule; independently pin Chromium executable+SwiftShader binaries, Node, renderer tree and FFmpeg hashes. If source resolves dynamic external URL, unknown dependency, symlink outside tree, mutable font or remote fetch: HOLD cache reuse until a verified dependency closure exists. No graph discovery is claimed here.
* Stage 2: select 3 independent production scenes (app UI animation, object macro, transition-heavy) and run native baseline vs proposed path with identical originals and output settings. Compare frame-by-frame decoded SHA for identical pipeline output or strict independent pixel metrics where capture representation differs, also manually inspect first/last frames and transitions. Reject a path that degrades graphics, sound, motion or captions.
* Stage 3: put cache around isolated mechanical renders (not creative QA), call trusted production implementation to render on miss, then retain the existing motion gate and human/vision audit before final assembly. Add a shared sharded disk budget and explicit eviction policy outside busy locks. For current CPU constraints, serialize expensive browser renders; distribute only independent shots across proven available workers.
* Stage 4: measure cold/warm production runs, memory, CPU, raw-pipe throughput and quality. Apply only measured improvements to lab branch first. Existing QA, proof-of-render and publication gates remain intact. Do not skip runtime sandbox checks.

Example integration (not runnable without trusted callback/verified closure):
```python
def recheck():
    return fingerprint(studio, dependencies=all_verified_source_files,
                       runtime_files=pinned_verified_runtime_files,
                       spec=render_settings, declared_complete=True)
key, inputs = recheck()
shot, mechanical = render_cached(cache, key, inputs, trusted_render, recompute=recheck)
# Existing full creative/audio/motion QA still required.
```

## Limits and licensing

Original Python code, no third-party source copied. The existing FFmpeg/ffprobe processes are external executables, independently licensed/configured on the host; do not redistribute binaries from this lab without checking their package and build-license terms. `fcntl`/POSIX requires Linux. Source/runtime lists are trusted caller data, and the cache must be private to trusted production workers; coordinated malicious edits, change-then-revert during a run, unlisted dependencies, and malicious receipt rewriting are outside this mechanical fixture's trust model. Rechecking with immutable input snapshots is the required production mitigation. No network access, package installation, secret access or publication occurred.

### V6 cold-probe hardening (2027-01-02)

The cache validator no longer allows ffprobe to auto-detect the partial output's demuxer. It requires an actual local regular .mp4 path (no symlink/directory), forces MOV, uses a file-only protocol whitelist, and explicitly disables data references/absolute external aliases. A non-video or multi-stream input is refused. The supported format remains silent local H.264 MP4 under the existing explicit spec, rather than an arbitrary upload.

The new regression creates a valid tiny local MP4 from deterministic raw RGB, then a local-only ffconcat text file disguised as .mp4 pointing to that fixture. Direct probe and actual cold cache callback reject the disguised file; no output/receipt is committed. Directory and symlink inputs are also rejected. No network reference or new native browser render used. Existing tests continue validating cold/hit, corruption and exact RGB/PNG fixture equality. Identity/security scope remains the trusted callback/private-cache model; this is not a sandbox or arbitrary-media parser assurance.

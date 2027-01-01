# Native segment reuse — measured, not a full reel render

**Status:** PASS for the supplied native A/B clips only. Local experiment, no changes to production or Muse and no re-render of either source.

## Source clips

The two existing, read-only files are in `core/realism-lab/evidence/`:
- `dot-realism-baseline.mp4`: 60 frames, 2 seconds, SHA-256 `43c10d4f1179c9baebefb821ad629f7fc5cb393a70911a65abbc1a37d2f0c263`.
- `dot-realism-enhanced.mp4`: 60 frames, 2 seconds, SHA-256 `96387002ed75394f415121c95c3a1ac8f71d9dabdcb3c4fa79646d7cb1556065`.

Both are 1080×1920, H.264 High level 4.0, 30 fps, yuv420p progressive, no audio, CFR, square pixels, identical color metadata, identical timebase 1/15360 and identical codec extradata hash. Both start with a keyframe, PTS zero, identical decode delay, and packet duration 512 timebase ticks.

## Proof

`segment_reuse.py` preflights all inputs, compares exact codec/extradata, geometry, color, SAR, timebase, B-frame delay and stream count. It checks all PTS/DTS and packet durations, requires the first frame to be a keyframe and rejects inconsistent metadata. A fixed local ffconcat manifest references safe local names. FFmpeg uses `-auto_convert 0 -c:v copy` and the same output video-track timescale. This deliberately avoids the automatic Annex-B conversion that can add SPS/PPS bytes.

All individual source and resulting MP4 probes/decodes force the local MOV demuxer with `-f mov -protocol_whitelist file -enable_drefs 0 -use_absolute_path 0`, and reject nonregular/non-MP4 paths. Only the fixed generated ffconcat file uses the concat demuxer; it is restricted to the file protocol, safe relative names and prevalidated local sources. Sources must be trusted and immutable during use; decoder sandbox requirements remain unchanged.

After assembly, every compressed packet hash and shifted PTS/DTS is compared against the authoritative A→B packet sequence. Then FFmpeg individually decodes both originals and the joined file, hashes all decoded YUV420p frames, and compares the complete ordered hash lists. There is no tolerance or visual approximation. A mismatch or changed input rejects the output. The validated file is created atomically with no overwrite of existing video.

Result: `native-A-then-B.mp4` contains exactly 120 frames over 4.000s, 2,439,047 bytes; SHA-256 `ef1b870dafc356b2564aac6dbd536c0e31e951741ba8aa4f0ccfa2fecd8b2428`. Ordered decoded-frame digest `2d74dec49de60b04512128071c23c9794ed3e234513f0003951228c249e5df94` proves identical decoded frames to the concatenation of the separately decoded source clips. The two runs produced identical output-file SHA-256.

### Measured wall times

Both measurements were on this shared machine at nice 15 with one decode thread. Main production was not interrupted.

| phase | first run | second run |
|---|---:|---:|
| Stream-copy assembler | 0.130s | 0.265s |
| Source preflight | 0.191s | 0.290s |
| Exact packet verification | 0.212s | 0.145s |
| Full decoded-frame proof | 3.787s | 12.181s |
| All assembly+proof | 4.321s | 12.882s |

The most recent hardened-code run is preserved in `benchmark.json`, with complete metadata and input/output digests and the same exact output SHA. The two preceding measured runs are shown above. The first was observed in the prior run's console; these two samples demonstrate load sensitivity, not a statistical benchmark. No re-encode benchmark: avoided CPU contention and unnecessary media rendering. The copy-only phase is cheap, but full proof is not free. There is no claim of overall 3D render speedup.

### Tests

`nice -n 15 python -m unittest -v test_segment_reuse.py` — five tests passed:
- Real A+B native copy and independently decoded pixel/order equivalence.
- Contract mismatches (profile, timebase, extradata, color metadata, width).
- **Actual incompatible file:** B was remuxed losslessly with timebase 1/90000; concatenation refused it, no output created.
- Missing/corrupt input rejected; output overwrite disallowed.
- Disguised local ffconcat text masquerading as MP4 is rejected by forced MOV in both probe and decode; a directory with .mp4 suffix is rejected before subprocess. No network request attempted.

Test source is `test_segment_reuse.py`; output `test-results.txt`. The 4-second video is a review-only assembly proof, not a reel for publication.

## Integration

Use only at independent *silent visual* segment boundaries. Do not split dynamic simulations, transitions or animations that span shots without proving continuity. Require a keyframe-start closed GOP, identical codec/extradata/timebase/settings, immutable and verified dependency closure from the shot cache. The current implementation proves decoder continuity after every copy; no blanket keyframe-only acceptance. No audio, subtitle, or full-reel timing metadata is carried in this assembly; those must be produced and verified against the final timeline afterward. Run normal QA on the result. Never silently re-encode to bypass incompatibility, nor lower quality. Return to the normal trusted render path.

The gate is intentionally conservative: non-30fps, dual streams, nonzero start, differing decoder delay, nonintegral timestamp steps or ambiguous container duration are refused. Some valid non-integer-second MP4s are therefore refused because container duration rounding can exceed the very strict tolerance; only relax after proving the actual packet timeline and exact decoded frame continuity. No creative approval, caption/audio proof, audience metric, or scheduling permission follows from these tests.

License: original code under the adjacent parent MIT license, standard library and installed external FFmpeg/ffprobe only. No downloads or external content.

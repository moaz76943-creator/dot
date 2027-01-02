# Exact local AAC stream-copy identity — one existing private reference

Original MIT Python tool for the missing audio-side proof. Silent segment-reuse
already proves video packet/frame identity; ADTS alone cannot prove MP4 audio
clock or priming equivalence. This lab validates one **existing** authorized
private HOLD reel (original historical code SHA recorded below), not a new video, voice,
TTS, music, commercial release, or general reuse approval.

- Only the exact 7,918,967-byte source SHA `cd6a129f1935e2068d15c09ffc4b61f0209c8d64995f305dfe6613da73b778df` is accepted by the audit entry point. Pinned regular `/usr/bin/ffmpeg` and `/usr/bin/ffprobe` bytes match the already trusted runtime, absolute binaries, sanitized environment, no shell. Local regular MP4/M4A opened without following leaf links, canonical path required, exact bytes before and after, open descriptor passed to subprocess. Force MOV demuxer, file-only protocol, disable data references and absolute data paths, explicitly apply edit lists. No arbitrary URL or alternate auto-detected demuxer. The internally generated fresh private copy alone is accepted as the second input; temporary output deleted after proof. The later hardened helper accepts only operation enum probe/pcm/copy (not argv/tool/options); every command checks the exact open local input descriptor/path inode, bytes, fixed tool hashes, and for copy a fresh owner-only 0700 direct `/tmp/dot-audio-copy-*` directory with only exact `copy.m4a` target. No alternate paths, existing output or link accepted.
- AAC-LC stereo/48kHz sample-clock and exact codec signature/extradata are compared; all 1,317 selected packets compared in decode order by payload SHA256, size, flags, absolute PTS/DTS/duration, observed skip/discard/reasons and stream start/end/padding fields. Exact f32le decoded PCM length, sample rate, channels, count and SHA compared with the pinned FFmpeg decoder (no resampling/channel remapping, no output audio file for PCM audit). No audio re-encoding/muxed video, only `-c:a copy` once and in-memory PCM decode. Any missing or differing evidence remains HOLD, never a normalized-timestamp approximation or retry.
- Optional absent padding metadata is UNKNOWN, not evidence of no trim. The observed edit-list-applied demuxed timeline is not proof that raw `elst` atoms match or that future muxers preserve clocks; full audio/video sync, loudness, word alignment, final visual/policy, release, and actual job approval are still separate. Exact packet/PCM identity is a mechanical reuse prerequisite only. Do not assume this proof establishes a different final remux/concat result.

## One observed copy and exact outcome

Actual `PASS_OBSERVED_AUDIO_IDENTITY` 7/7 comparisons; one owned private output
677,140 bytes SHA `13194c32371d87955158e210a45cdbc7108e0376bf16492be3786ecf37f5ba54`; discarded after checks, no private assets or paths published. Original source SHA verified independently after audit, unchanged.

- Exact stream start 0, duration/end 1,347,168 sample ticks, packet first PTS and DTS −1,024 (Skip Samples 1,024; discard padding 0), last packet begins 1,346,560 and duration608. Packet payload sequence SHA `84ed5c0acbc8782cfd47ee163226b0506721706b4367f8a6e515935d31c5cca5`, clock sequence `d546d622db4a4f6e7b5e076a0af2f154eaf48c71d31411dcfd2f035eb5ad6400`, full packet sequence `0c1814edffc87e3676b2910e8704be1f29593fc5a56cb6178d5ba713f8349f66`, observed flags/skip sequence `a71a2ca0168eed59d78a5e9f0ff0ee9036a75a53bebb8e34cab1fd7eaf610dbf`. All exact in both files.
- Decoded PCM 1,347,584 samples/channel, 10,780,672 bytes, exact SHA `4a98cc2d8859e6e11065d40d4a94bfab1177573aafb861bef8b90cb19245dd44` each. Decoder emits 416 samples beyond the declared stream duration in both streams; do not equate the decoded sample count with the presented edit-list span or infer A/V sync from equality.
- Copy-only wall 0.109s, original packet probe0.200s, copy probe0.146s, both PCM decodes0.424s, complete proof0.906s single observation. No rendering or throughput measurement; audio streamcopy is not a measured full-reel speedup.
- Original measured code SHA `ba908f89d02554dd3ffabdaf09230d3348b7186a0a6052181bb5a61e08b5b45b`. Compact evidence JSON SHA `5844e51d1242a58c9267b11a27e800453412a20db4d05f4edd73d4ed8bdc1a11`; no private source path, no output media.

`python -B -m unittest -v test_audio_reuse` runs only synthetic controls, not
media commands. 9/9 original tests passed before the one actual extraction; the hardened 12/12 tests pass including fixed enum/forged capability/linked or illegal copy targets, child call mocked and never invoked on rejected requests. Additional original controls: exact descriptors, payload/size,
absolute clock, codec/extradata/padding, skip/discard, missing/different PCM,
invalid packet/container/audio streams/start/end. The actual audit is intentionally
not a generic CLI or an automatic release test; any future separate authorized
use must reverify exact inputs and final mux in addition to complete release QA.

**Post-proof hardening:** the recorded PASS and timings apply to the original measured source hash only. The current code has the same fixed FFmpeg/ffprobe argument vectors but stricter operation/descriptor/path guards. It was not run on actual media again; 12 synthetic tests only. The old measured source bytes are retained privately; no media or private working path enters this public module. Hardened command boundary actual replay remains unverified until a future sanctioned use.

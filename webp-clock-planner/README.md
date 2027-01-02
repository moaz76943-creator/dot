# Animated WebP clock planner (optional post-export lab)

Original MIT source, Python standard library only; no CLI writing paths, no decoder, encoder, provider/network, or integration with a production/export gate. No actual media clip was processed by this module. Every test uses generated structural fixture bytes; their VP8L headers are deliberately minimal, **not independently decoded pictures**.

The [official Google WebP container specification](https://developers.google.com/speed/webp/docs/riff_container) defines the RIFF chunk size, padded chunks, extended animation header, ANIM and ANMF framing, 24-bit little-endian duration in milliseconds and frame offsets/rectangles. Its [lossless bitstream specification](https://developers.google.com/speed/webp/docs/webp_lossless_bitstream_specification) defines the signature and packed width/height/version/alpha header. The parser intentionally admits only a conservative subset; unsupported chunks/flags, malformed sizes/padding/order, rectangles extending beyond the canvas, duplicate headers, incorrect image dimensions, non-keyframe lossy headers, malformed raw alpha length and unexpected metadata are HOLD. Partial/delta rectangles may overlap spatially between different frames (normal animation compositing), but chunk byte spans must never overlap; this does not verify compressed entropy data or actual pixels.

For an exact declared constant-rate export of n slots at rational FPS p/q:
- Compute absolute boundary i as nearest integer to i × 1000q/p milliseconds (ties upward).
- Adjacent differences are the new durations; every absolute boundary including the terminal one differs by at most 0.5ms.
- Require 1–60 FPS, each duration >10ms, original durations are floor/ceil of the same ideal slot duration, declared exact slot count and each expected per-slot ANMF content SHA256 in order. This is a narrow rounding-only proposal, not arbitrary retiming.
- Return a **new** byte string with only duration bytes changed. Verify all non-duration ranges and ordered payload hashes exactly. No frames are inserted, duplicated, merged, deleted or transcoded.
- Independently admitted source-slot mapping is required from the trusted export stage. Extracting the expected hashes from the same artifact is not independent proof. Count/hash consistency alone cannot detect a wrong but identically declared source frame, invalid bitstream, or malicious receipt.

Example (pseudocode; no source files opened by module):
```python
from webp_clock import plan_retime
candidate, receipt = plan_retime(admitted_bytes,
    fps_num=15, fps_den=1,
    expected_slot_hashes=independently_verified_ordered_ANMF_hashes)
```

A generic 260-slot 15fps arithmetic example has ideal duration 52,000/3 ms and nearest terminal 17,333ms. This is a synthetic clock regression only; no actual exported video was repaired, no content or prior review is inferred. Existing failed exports remain unchanged. If this is later approved as an optional export stage, preserve original, write separate new artifact, independently decode both with trusted decoder, verify exact source slot order/decoded pixels/compositing and actual timestamps, test mobile playback, and rerun existing strict QA. Never downgrade an earlier failure or treat receipt as full decode/approval.

Tests: `python -B -m unittest -v` (23 structural and synthetic timing/mutation tests).

**العربية:** أداة اختيارية لتوزيع مللي ثانية التوقيت بين الإطارات دون إعادة ترميز أو اختلاق إطار، ضمن عقد إطارات مؤكد مستقلًا. لا تعتمد جودة الفيديو ولا تعالج ملفًا سابقًا، وتبقى مراجعة فك الترميز والتوقيت الفعلي والهاتف إلزامية.

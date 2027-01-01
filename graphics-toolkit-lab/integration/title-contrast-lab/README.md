# Title contrast and composition preflight (read-only, sampled)
Purpose: detect low contrast on bright product backgrounds, actual planned bounding/coverage collision, later-layer occlusion and unsafe layout **before expensive render**. Pure standard-library code, no external commands, no browser, no OCR, no media generation, no editing or publishing. RGB frame buffers and masks are supplied by separately trusted rendering pipeline.

## Required capture contract
For every declared title sample provide:
- SDR sRGB pre-title frame buffer, actual dimensions and exact sampled frame index. The frame should contain scene/background before the title and before modeled title backplate/above-title layers; do not feed composited title as if pre-text.
- Actual renderer-measured title rectangle in native pixels (x0,y0 inclusive, x1,y1 exclusive), actual foreground RGB and opacity. Pass renderer-generated anti-aliased glyph coverage bytes aligned exactly to this rectangle (one byte per pixel, 0–255). Font and line wrap are renderer responsibilities; box-only fallback is conservative and **cannot PASS** even if no failures.
- Optional title backplate with exact rectangle, RGB and opacity. Include later over-title layers in actual source-over order, exact bounding rectangles + flat RGB/alpha. Model title safe area and declared critical object rectangles (e.g. important cutaway component/controls). No arbitrary path or input URI accepted by module.
- Use representative frames at shot boundaries and around title transitions, expected title content/layer changes, and within every interval; pass explicit sorted unique expected frame indices to audit_sample_set. Missing/reordered samples HOLD; one failed sample fails the sequence. Dense/full-motion QA remains separate.

Example:
```python
from title_contrast import Frame, Rect, Layer, Title, audit_title
# rgb_bytes = background renderer output, glyph_core_alpha = exact title alpha mask
f = Frame(1080, 1920, rgb_bytes, pretext=True)
r = Rect(80, 102, 1000, 172)
t = Title(r, (255,255,255), glyph_mask=glyph_core_alpha)
result = audit_title(f, t, Rect(60,90,1020,1620), critical=[Rect(100,400,980,1350)])
```

## Fixed development gates
- Relative luminance + contrast ratio on actual sampled final foreground/background after specified alpha compositing (SDR sRGB approximation). Use 4.5:1 as stricter accessibility-inspired target for moving text, even when large fonts could justify lower static thresholds; 3:1 severe. Fail if >5% sampled glyph cores below 4.5 or >1% below 3.0. These fractions are engineering guardrails, not claimed evidence of actual reading speed. Inspect any borderline case independently.
- Exclude antialiased edges from contrast core samples (alpha >=230). For no-mask fallback, evaluate conservative whole rectangle and HOLD if no measured fail. Deterministic bounded sampling, 32768 nominal title/core samples (grid for rectangles, ordinal stride for glyph cores). No unbounded time series (>120 declared frames rejected).
- Reject title and visible backplate outside explicitly declared safe rectangle; no assumption that generic screen bounds equal platform safe area.
- Above-title source-over alpha >=95% cumulative counts as hard occlusion; >0.5% of sampled glyph cores fails. This catches later opaque layers covering text even when color coincides. It does not detect arbitrary 3D occlusion unless those layers are represented in input.
- For each declared critical rectangle, alpha-weighted sample coverage of title/backplate/above-layers >5% fails. A readable dark plate over key content is therefore not automatically acceptable. It is a conservative region overlap metric, not actual semantic segmentation or occluded visible object area.

## Actual C011 failure diagnostic (not a definitive pre-title gate receipt)
Approved local task evidence was already rasterized 540×960 preview with white 68px Arial headline at native x80..1000 top102 and subtitle beneath. Pretext raster and measured glyph mask not available. Five frames decoded using already-installed FFmpeg, no rerender. Original sheet manually inspected: white housing behind title at highlighted intervals, dark background at control intervals. Approximate adjacent bands x40..500, y44..50 and y88..94 at preview scale (based on one-line CSS title box; text height/wrap not pixel verified). Compare adjacent pixels with planned white title, not title itself. p10 and fraction below 3:1:
- 3.5s: 16.52, 0%; no adjacent low contrast seen.
- 6.4s: 1.44, 100%; risk.
- 23.6s: 1.44, 50%; risk.
- 25.2s: 1.39, 50%; risk.
- 28s: 16.52, 0%; no adjacent low contrast seen.
All five results remain HOLD_PRETEXT_REQUIRED, because encoded title cannot reveal hidden scene background and adjacent bands cannot prove actual title contrast. This diagnostic is useful for reproducing known failure, not certification. Raw sampled RGB hashes, preview SHA256 and detailed metrics in evidence/c011-adjacent-proxy.json. No source file/video/image copied or modified.

## Representative fixes (synthetic 160x120 pretext RGB and exact synthetic core glyph pattern)
White headline over bright hero: 1.31 ratio, all samples severe, critical overlap 6.3% -> FAIL. Dark backplate over same hero: 14.13 ratio but 17.2% critical content opacity -> FAIL. Reserving actual dark heading space above the hero: 16.41 ratio, zero overlap, exact synthetic mask -> PASS_SAMPLED_GLYPH_CONTRAST. This is not a C011 rerender or proof of a fixed reel; recommend moving critical object/camera framing to leave genuine reserved headline area, then capture actual pretext+glyph mask at title boundaries and within intervals. A backplate only where it does not hide critical content.

## Tests and limits
```bash
python -B -m unittest -v test_title_contrast.py
```
10/10 tests passed. Negative cases: white-on-white, transparent insufficient plate, above-title hard occlusion, unsafe placement, content overlap, missing/reordered samples, encoded-raster/no mask HOLD; pixel-correct synthetic positive. No OCR, font/word readability, grammatical/semantic evaluation, repeated-scene detection, actual alpha reconstruction, audience retention or production approval. Explicit title placement/critical regions must come from trusted scene director; no claim to infer them. Standard sRGB approximation ignores HDR, nonlinear blend variants, glow/text shadows and renderer-specific anti-alias behavior unless supplied as modeled layers. Passing sampled contrast alone does not prove continuous frames or premium cinematic visuals.

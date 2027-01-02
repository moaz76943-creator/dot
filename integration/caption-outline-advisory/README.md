# Optional caption-outline contrast advisory

Original bounded NumPy diagnostic of actual aligned caption RGB evidence. A pale background can have low fill/background contrast while a dark rendered outline contributes visual separation. That distinction is useful for review but does not authorize ignoring a fill-only requirement or certify readability. No threshold adjustment, renderer, image editing, OCR, mask generation, actual gate override or publishing.

## Contract

Supply matching bounded uint8 RGB arrays: exact clean background **before** the analyzed glyph layer, and actual final image at the same size, pixel coordinates and color interpretation. Supply independently authored exact bool glyph-fill and stroke-ring masks on this raster, disjoint and aligned to the real rendered layer. No masks inferred from the final RGB, no reconstruction from text boxes or known expected style, no assumption that an opaque composite can establish the ring. Explicit `verified_independent_inputs=True` is the caller's attestation, not independent origin verification. If actual clean layer, masks or final are absent, the status stays HOLD. Trust and inspect source registration externally before use; this module never aligns or transforms input.

For each input, the module compares:
- actual final fill RGB vs clean background at the fill mask;
- actual final stroke RGB vs clean background at the stroke mask;
- actual adjacent fill vs stroke RGB, one nearest deterministic sampled stroke per fill perimeter pixel within two pixels, separately.

Ratios use linearized sRGB relative luminance and contrast formula (Lmax+0.05)/(Lmin+0.05). Reports min, fifth percentile, median and fraction at fixed diagnostic reference **4.5** for each comparison; no score or calibrated video readability threshold. The fill-only metric remains reported even if outline support is observed. A weak black outline against dark background remains HOLD even when the fill-background contrast is strong; this is not a claim the complete caption is necessarily unreadable.

Require at least 24 fill/stroke samples and matched perimeter pixels, 80% fill-perimeter pairing and 60% of declared stroke within four four-neighbor expansion steps from fill. These bounded synthetic advisory values do not represent optical glyph width requirements or semantic continuity. Character/word components can naturally be disconnected; the module checks local adjacency rather than incorrectly demanding one connected glyph component. Wrong/overlapping/absent masks or insufficient local ring stay HOLD. Bounded deterministic background samples outside the union compare actual clean and final RGB to flag broader mismatch; average maximum-channel error >2 or 95th percentile >8 indicates uncertain registration. This is a coarse advisory and cannot prove pixel-perfect registration or exclude hidden independent changes. Anti-aliased soft pixels, color management, compression, other overlays or mismatched clean background can require HOLD even if the video looks good.

`inspect(clean_rgb, final_rgb, fill_mask, stroke_mask, verified_independent_inputs=True)` returns HOLD or `OUTLINE_CONTRAST_SUPPORT_OBSERVED_ADVISORY_ONLY`, with contrast/coverage details when measurable. All outcomes keep production_ready, semantic_approval, overrides_actual_gate, threshold_changed and edit_performed false. A matching-looking ring cannot itself prove actual glyph identity/transcript/timing or actual fill emission when fill color equals background. Use actual visual review, native glyph-layer receipts, existing caption checks and other release gates unchanged; no automatic release.

## Synthetic tests

Run `python -B -m unittest -v test_caption_outline.py` in the existing trusted NumPy environment. Eighteen synthetic fixtures include pale background/white fill/black outline, dark background, inverted dark fill and bright ring, weak or absent outline, missing side, disconnected and overlapping masks, incorrect alignment, missing provenance/inputs, invalid dtype/shape, insufficient samples, unchanged stroke and immutability. These are not actual font-rendered production captions and do not validate any actual media or codec behavior. No private footage, masks, source fingerprints, file paths, prior measurements or receipts are included.

# Foil hero – initial A/B HOLD

Original two-sheet rolling/nip visualization. Review-only, no production claims or publish. Manufacturer FAQ (ordinary vs nonstick foil): https://www.reynoldsbrands.com/faqs/which-side-aluminum-foil-non-stick ; industry processing: https://www.aluminum.org/processing-101 . Sheet geometry, scale, bending and animated rollers are illustrative, not a simulation of a commercial foil line. No food/health/safety advice.

Same fixed absolute-time geometry, camera, illumination and PMREM panels in A/B. Both use conductor metalness=1. A uses .34 roughness on both surfaces, B .145 roller-contact face and .53 facing-foil matte interior. Thin closed ribbons have explicit face groups, edge strips, smooth wave and fixed sample count. Rear nip separates the two strips; width 2.65 in scene units, 72 longitudinal ×24 lateral segments per face. No baked text, external assets or media.

## Verified

- Run node --test core/foil-hero-lab/foil.test.mjs from graphics-toolkit-lab: 5/5 pass for nip, nonintersection at matched z/61 times, bounded geometry, absolute random seek, material-only change.
- Actual renderer stills at frame45 (1.5s), 540x960: page errors empty. Cold seek+capture A1887.820ms / B1456.095ms. One cold sample per mode; no runtime guarantee or full-reel extrapolation.
- evidence/review-45.jpg: left A, right B. Right lower sheet clearly less specular; upper appears dark blue rather than clearly shiny.
- Critical visible defects: roller Euler rotation tilts the roller body out of its fixed cap axis, creating detached cap fragments and confusing foreshortening; left foil exits frame; flattened top sheet fails strong reflection. Neutral title region above useful but subject framing poor. **HOLD**, not an acceptable visual or production reference.

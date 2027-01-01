# Lottie-web path effects: quarantined source, not whole player

Chosen instead of PixiJS because Dot already has scalar motion/absolute seek (Anime.js) and a Three.js scene engine. The unfilled capability is **moving along and trimming vector paths** for kinetic wipes, animated outlines and callout masks, without adding a second graphics runtime. No language/user interface stock animation copied. Official source https://github.com/airbnb/lottie-web, exact commit bede03d25d232826e0c9dca1733d542d8a7754fb, pinned LICENSE MIT (Bodymovin), 337 entries in upstream tree. Preserved 11 JS files + LICENSE = 31,390 bytes; 17 static internal import edges resolve, no external static package import. All Git blob IDs + SHA256 + sizes recorded and matched. No install, checkout, player execution, remote scripts, binaries, assets, public modifications or registration.

## Actual reusable source

* PolynomialBezier.js: cubic coefficient construction, absolute point(t), derivative(t), tangent angle, normal angle, curve split, approximate bounds/intersections. No static imports. Useful for vector shapes, 2D masked reveal curves, object-trace paths and visual pacing independent of frame order.
* bez.js: buildBezierData, segment length, getPointInSegment and getNewSegment for distance-aware lookup / curve trimming. Includes actual pool+array+common helper closure. A curve-length setup can be precomputed once, letting render use cached sample table rather than repeatedly subdividing curves.
* ShapePath and shapePathBuilder: internal control point arrays and conversion to cubic SVG path commands using caller-provided coordinate transform. Useful for our own canonical vector path descriptor (no after-effects dependency).

## Important source-review findings — hold before runtime

1. PolynomialBezier's quadratic derivative root helper returns no roots when the quadratic coefficient is zero. A cubic with quadratic degree degeneration (linear derivative with an internal extremum) can yield incorrect bounds. Add a reference regression and independent fallback; do not claim universal exact safe-zone calculation.
2. Recursive curve intersections can branch four ways each level. It also uses strict box overlap, so touching boxes/endpoints and zero-area curves need special tests. Keep any intersection work in one-time planning; cap recursion and input complexity. Never use as the final physical-collision or safety detector.
3. buildBezierData caches using only x/y component strings (even though it accepts higher-dimensional vectors) and omits the configured subdivision count. It has no explicit cache bound or eviction. Restrict this candidate to *2D paths* with fixed sample config. For 3D camera or scene motion use independent Dot path math that keys all axes.
4. getNewSegment returns a shared Float32Array scratch buffer. Copy returned values before retaining them in an asset cache; pooling lifetimes also must be respected.
5. common.js reads navigator.userAgent at import and carries browser/DOM helpers/global random reference; all local imports are extensionless. This is not a free-standing Node execution qualification. Do not shim browser objects or disable security to get it running. Use separate reviewed build/browser test and explicit deterministic branch. 
6. ShapePath uses mutable pooled arrays, matrix host needed by shapePathBuilder; preserve explicit control point convention (relative vs absolute). bez.buildBezierData accepts offsets for tangents; PolynomialBezier takes actual control points. Validate conversion or visual effects can subtly change.

These are static source observations, **not tested bug results**, full safety review, or an execution approval. Only source identity and local static-import closure are verified.

## Reusable design proposed for Dot

* Asset prep accepts closed/open cubic path, normalized 2D points + control tangents, stroke width, safe region and source id. Enforce max segment count and finite numeric data. Compute absolute coefficients, solve extrema safely, validate silhouette/safe-zone and sample arc length offline with fixed sampling tolerance. Cache immutable path/trim samples with SHA of all coordinates/config/commit. A temporary worker can be discarded after its fixed-size asset batch; no unbounded shared cache in production.
* Director controls one scalar distance parameter from the existing deterministic clock. At frame i, use absolute time i/fps, choose interpolated point on precomputed distance-to-t table; it remains independent of render order. Use tangent for rotation, stroke offset for reveal, and SVG clipPath/CSS transform. A static path SVG 'd' serialization is computed once. Only transform/stroke/clip parameters should change per frame. Layering follows existing compositor safe zones; no intentional duplication of shots.
* Geometric bounds include actual stroke width, transform and filter margin; do not rely on upstream bounds without proving quadratic-degenerate cases. If current SVG effects handle a scene already, no extra dependency or runtime overhead.

## Qualification before promotion

1. Straight line, highly curved S, quadratic degeneracy, zero length, reversed path, joined segments, closed loop and near-tangential contact; use independent numerical reference with fixed error tolerance (e.g., <=0.5 screen pixel after transform; proposal, not measured). Verify exact endpoint and pre/post hold, finite derivative fallback, length monotonicity, no shape distortion.
2. Random frame-order/repeats at 24/30/60 FPS and multiple lengths; require same output for same frame and no wall clock/random state. Confirm no leaking cache across coordinate/config changes, 3D paths rejected and scratch buffer not aliased.
3. Same-motion A/B CPU benchmark at 1080x1920 for 60 frames then full reel (startup/path prep separately vs frame runtime). Count DOM mutations, elapsed render, RSS, per-frame timing. Inspect visual contact sheet and actual MP4. Do not claim speed gain without evidence.
4. Only after independent source/runtime review, locked dependencies and sandbox proof, integrate through small original adapter to the existing clock and scene APIs. Keep full Lottie player, external interpreters, assets, audio and unneeded rendering routes outside the lab.

**Status:** SOURCE_IDENTITY_VERIFIED; STATIC_IMPORT_CLOSURE_VERIFIED; EXECUTION_SAFETY_NOT_REVIEWED; FUNCTIONAL_TEST_NOT_RUN; PRODUCTION_HOLD. No unreviewed import/auto-registration.

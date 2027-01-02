# Piecewise photo-mesh vertical compression map — pure original math (MIT)

Reusable JavaScript mapping API, no dependencies beyond Node for tests and
benchmark. It contains no private image, asset dimensions or imported private
code, no rendering, media reads, network, file I/O in library, or production
registration. Inspired by the differentiation of rigid and compressible regions,
not by the content of a specific photo. Original pure implementation.

## Contract

```js
const p = profile({width: 400, height: 600,
  bands: [{y0: 60, y1: 500, endScale: 0.5, ripple: 0.03, phase: 0}],
  rigid: [{y0: 80, y1: 120}],
  keyframes: [{time:0,progress:0},{time:1,progress:1},{time:2,progress:1}]});
const {xs,ys} = gridAxes(p, 20, 10); // keeps exact piecewise boundaries
const state = compile(p, 0.8);      // compile once per scene time
const vertices = state.mapGrid(xs,ys); // Float64 x,y output
const [x,y] = state.mapPoint(200, 300);
const sourceY = state.inverseY(x,y);
```

Positive dimensions to 1e6, bounded dense arrays (own data elements only; sparse/inherited/getter indexes rejected), disjoint compressible intervals,
independent disjoint protected rigid inserts can cross bands. Missing gaps are
rigid, and rigid inserts split/override even a compressible band without changing
its own length or width. No pixel API, image paths, perspective/rotation/width
warp, arbitrary executable configs or hidden I/O. Coordinates are y-down. Source
y=height anchored exactly; anything below the lowest compressible segment remains
identity. The top rigid region is a pure translation. x is unchanged everywhere.
Piecewise interval boundaries are strictly ordered and mapped identically from
both adjacent regions. Keyframes use smoothstep between bounded progress values,
start at 0, time strictly rises; a hold or restoring trajectory is allowed without
overshoot. `compile` accepts only a validated profile. No automatic physics or
physical pressure/pump claim; geometry is illustrative.

For progress p, band scale `s = 1 - p(1 - endScale)` with `endScale >= .05`.
From the anchored bottom, sum lower-band shrinkages to get rigid shifts. Optional
ripple `a = p*ripple`, normalized z within a band, `Y = out0 + outSpan * (z + a*sin(2*pi*z)*cos(2*pi*x/width+phase))`.
`|ripple| <= min(.12,(1-endScale)/(2*pi))` makes spatial determinant
`det J = (outSpan/span)*(1+2*pi*a*cos(2*pi*z)*cos(angle))` strictly positive;
identity in x makes this exactly the 2D Jacobian determinant. Same amplitude bound
also prevents upward motion as increasing p compresses a y-down band: the temporal
ripple term is bounded by its remaining local shrinkage derivative. At boundaries
there is position continuity, not a claim of C1 derivative continuity (right-side
analytic derivative convention; bottom left). Output endpoints match exactly.
Inverse finds the applicable output interval by binary search, uses direct affine
inverse or bounded 48-iteration local nonlinear bisection; no global per-point
profile recomputation. `mapGrid` precomputes per-band x phases and per-row terms,
then fills a reusable Float64 buffer without per-vertex allocations. Minimum
axis separation avoids nearly coincident floating vertices; regular y samples near
mandatory band/insert cuts are omitted to retain the true cut exactly. Mesh users
should preserve these boundary samples and revalidate final Float32 GPU buffers,
triangles and visible alpha bounds after downstream coordinate/quantization changes.
No assertion of photorealism, preserving semantic meaning of arbitrary textures,
physical volume conservation, or full clip approval.

## Actual synthetic local evidence

`node --test deform.test.mjs`: **10/10 PASS**. Tests cover malformed/close/overlapping
boundaries, oversize/NaN/ripple limits, rigid insert crossing bands, exact start/end
and bottom anchoring, fixed x, continuity and inverse/jacobian numerical agreement
across three distinct shapes, compression time monotonicity with return/hold,
absolute grid matching and no triangle folds at 61 sampled times, invalid inverse
queries, malformed axes, empty profile, sparse/inherited/accessor array indexes without invoking getters.

`nice -n 15 node benchmark.mjs`: 1600×1000 wholly synthetic profile, 59×133 grid,
7847 vertices, 15312 triangles, 61 time samples, six alternating warmed repeats;
profile compilation included each frame in both paths. Comparator is the same
compiled-state point mapping versus batched output (not the original private
renderer, not deliberately recompiling per vertex). After dense-array validation hardening, direct median 34.422ms; batched
median 5.985ms across 61 frames, observed **5.75×** pure geometry speed ratio.
Maximum coordinate difference 2.274e−13 (rounding), min signed double-triangle
area 5.024, min analytic determinant bound .260619; max sampled inverse error
5.685e−13. The exact new measured receipt is `benchmark.json`; all previous valid geometric invariant values are identical. The earlier 7.63× observation preceded the boundary fix and is not the current measurement. Timing variability and new validation mean no precise overhead attribution. This is math/CPU
vertex-coordinate generation only, not renderer speed, actual frame captures,
full-reel performance, quality approval or any private photo proof. No renderer
or asset was invoked. Integration remains a proposal for the separate reviewed
production owner.

## Independent historical visual evidence (not this generalized code)

`historical-visual-receipt.json` records two actual private native 2-second clips created using separate, specific photo-projection implementations. The first has genuine large visual transformation but an intentionally static finish; the second shows storage fit, with subtle frontal depth. The raw project images and videos are not distributed. The generic module above has not yet rendered these textures; no claim of matched pixels, full-reel throughput, or publishable quality.

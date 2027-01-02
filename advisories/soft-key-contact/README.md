# Optional finite-key and contact shading helper

Original first-party pure JavaScript source derived from a bounded studio
lighting experiment. This is a **lab candidate** only, not a default renderer
feature, automatic integration, photorealism guarantee, physical lighting
solution or production approval. No browser, renderer, Three.js, external code,
media, machine paths, historical private measurements, or assets bundled.

## Functions
- finiteKeySamples(center, intensity, radius, shadowMapSize=512): five
  symmetrically offset directional light samples around a key center, weighted
  0.28 at center and 0.18 at each offset. Orthogonal offset plane (stable even
  near y-axis), preserves weighted centroid and total nominal intensity.
  Returns plain fresh data only; renderer must explicitly instantiate light/
  shadow passes. broadKeySamples() retains the original example parameters.
  Radius and intensity are bounded illustrative parameters, not calibrated
  emitter dimensions. Five 512-square shadow maps imply five maps' worth of
  texels, not one; actual raster/render time and memory depend on implementation.
- contactProfileOpacity(inner, outer, radialDistance, narrowWidth=.052,
  broadWidth=.145, narrowWeight=.20, broadWeight=.07): bounded radial double
  Gaussian falloff outside solid or annular footprint; illustrative contact
  darkening profile, not physically traced occlusion or object-material model.
  Geometry/contact scale must be verified for each scene. contactOpacity()
  retains three example profiles; these names are not a universal material
  calibration or measured dimension.
- penumbraWidth(samples, plateau=8): simple robust plateau-to-plateau sampled
  dark→lit 10–90% width, contrast and max step/reverse step diagnostics.
  Declared stable endpoints, finite dense luminance samples in 0–255 required;
  ambiguous crossing, unstable/weak plateaus return UNKNOWN. Broad transition
  or numerical width alone is not visually soft, accurate or beautiful.
  Discrete directional lights can cause tiered shadow gradients/multiple
  edges; measure and inspect actual frames, not just the width. No automatic
  aesthetic threshold or release decision.

## Evaluation and limits
For a separately approved native A/B, keep geometry/material/camera/exposure/
all unrelated light and action unchanged, test same frame and same renderer,
record actual pixel profile and per-frame wall time, inspect contact and shadow
tiers. Avoid fake darkness, mismatched contact position, or flattened
materials. The finite-emitter approximation can be expensive on CPU because
multiple shadow passes are rendered; use only where measured benefits justify
the cost. A simpler single-key alternative remains valid. This package does not
change existing engine/scene defaults and does not make a material photoreal.

Pure Node test: node --test soft-key.test.mjs
12 synthetic tests cover weighted key invariants, offsets near axis,
input bounds/accessor holes, no shared returned state, annular/solid profiles,
penumbra/tier/multiple crossings and malformed inputs. No actual renderer,
object geometry/material integration tests, or performance benchmark included.

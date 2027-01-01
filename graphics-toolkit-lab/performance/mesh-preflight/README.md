# Offline mesh descriptor gate — original Python preflight

**Status:** tested procedural fixtures. This code does not install or execute Manifold, glTF libraries, or external source. It is not a library comparison, a mesh repair engine, an importer or a renderer. Use during cached asset builds, not per frame.

## Contract

Provide UTF-8 JSON bytes or text (max 24 MiB) rather than a filename. No file opens, URI following, shell commands, package imports beyond the standard library, or network.

```json
{
  "vertices": [[0,0,0],[1,0,0],[0,1,0]],
  "triangles": [[0,1,2]],
  "normals": [[0,0,1],[0,0,1],[0,0,1]],
  "uvs": [[0,0],[1,0],[0,1]],
  "material_groups": [{"material":"steel","start_face":0,"face_count":1}]
}
```

Required: nonempty vertices (max 100,000 finite xyz coordinates), nonempty triangles (max 200,000 triplets of zero-based integer indices). Numbers are bounded ±1,000,000. Boolean indices are disallowed. Optional: per-index normals (unit tolerance default .02), UV pairs, either ordered covering material groups or one material ID per face. UVs need not be in [0,1] because tiled textures are valid. Reject unknown fields, duplicate JSON keys, nonfinite numbers, malformed arrays, material overlap/gaps. Invalid schema raises DescriptorError; geometric failures return `pass:false` and bounded issue detail (50 examples); the counts retain all recorded issues. Component details limited to 128 reports.

```python
from mesh_preflight import load_descriptor, inspect_mesh, verify_preserved
before = inspect_mesh(load_descriptor(payload), expected_components=1,
                      allow_open=False, require_outward=True)
# trusted build can run only after independently validating its source and sandbox
after = inspect_mesh(load_descriptor(built_payload), expected_components=1,
                     allow_open=False, require_outward=True)
attributes = verify_preserved(before, after)
# exact attribute lists plus closed topology preflight only; still inspect the asset
```

## What is checked

- Triangle index range, repeated indices, orientation-independent duplicate face, collinearity and near-zero area (cross magnitude relative to largest squared edge, default 1e-12).
- Exact index-based edge multiplicities, boundary vs closed, inconsistent oriented shared edges, nonmanifold edges (>2 incident faces). Deliberate open surfaces allowed only with allow_open=True; nonmanifold/winding rules still apply.
- Edge-connected components, optional exact component count, unused vertex count, aggregate and per-component AABB.
- Signed volume for each otherwise geometrically valid closed, consistently oriented component, using a local component-centered origin and compensated summation; optional outward requirement; near-zero enclosed volume rejected. No volume claim for open components or invalid triangles.
- Canonical numeric-array SHA for positions, triangle index array, optional normal array, UV array, resolved ordered face-material array. `verify_preserved` detects changed/removed explicit attribute lists (or any supplied digest field). It compares exact ordered value sequences, not correctness of a topology remap. Always compare position/index digests too if topology must be unchanged.

## Important limitations

Topology is connected through shared **indices**, not coincident positions. A valid glTF primitive can split vertices at UV, normal, or material seams and appear open here even if physically watertight. Keep the original exported index/attribute descriptor unchanged; use a separate explicitly validated welded topology for solid analysis when seam-preserving mapping is available. Do not alter UVs/normals to satisfy the gate. The standalone gate does not check self-intersection, nested solids or cavity orientation, vertex-link/fan manifoldness, overlapping coincident surfaces, mesh intersection, transform handedness, correct supplied shading normals, UV stretch, winding vs rendering conventions, texture/font integrity, animation, or aesthetics. Edge manifoldness alone does not certify a Manifold solid. Large-coordinate cancellation is reduced but no exact-predicate geometry kernel is claimed.

## Real fixture evidence

`nice -n 15 python -m unittest -v test_mesh_preflight.py`: **9/9 PASS** in 0.177 seconds.

Fixture: 512 separate procedurally defined outward unit cubes (4096 vertices, 6144 triangles, JSON 139,161 bytes). Parsed + validated in **0.158s** on shared CPU. No library benchmark or production speedup extrapolated. Other tests validate unit cube volume 1.0, large-coordinate translated cube volume 1.0, allowed/rejected open surface (4 boundary edges), disconnected shells, inward winding policy, inconsistent winding, nonmanifold edge, duplicate/degenerate/out-of-range triangles, invalid JSON/nonfinite, material coverage and exact normal/UV/material changes. Evidence: `benchmark.json`, `test-results.txt`.

## Safe integration

1. Convert a separately trusted geometry source into this descriptor without loading external glTF buffer/texture URIs; require importer and toolchain provenance.
2. Validate build input, record descriptor SHA/settings/tool versions; validate output and attribute contract before admitting it to the shot cache. Bound resources and preserve declared intentional changes instead of requiring unrelated before/after topology identity.
3. For glTF export, independently verify exact buffer/accessor bounds, transforms, primitive/material/texture mappings and no external references. For actual CSG, use robust independent solid checks, self-intersection tests and expected physical dimensions/volume plus rendered visual inspection.
4. Fail only the affected asset build and never cache a failed descriptor. Do not put this check in the per-frame renderer.

License: original source under adjacent parent MIT LICENSE; no third-party code, assets or packages.

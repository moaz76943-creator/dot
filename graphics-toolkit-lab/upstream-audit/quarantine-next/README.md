# DOT next graphics source quarantine — topology and asset optimization

Two complementary tools were absent from the lab's existing source inventory. Official Git remotes were contacted and pinned via shallow partial fetch, with no checkout/install/execute. 22 files = 250,170 B, exact SHA-256 and Git object identity in MANIFEST.json, and root/nested permissive license notices preserved. No package manifests, project scripts, binaries, agents or private data. Neither upstream subset is eligible for automatic loading. Source identity VERIFIED; safety review for actual execution NOT DONE; function verification NOT RUN; production HOLD.

| Tool | Source slice | Commit | Practical purpose |
|---|---|---|---|
| Manifold | 8 public C++ headers (local include closure verified), math.ts; root and relevant Apache licenses | aed97383acd094afca00a20968bc1c1cf9bb3167 | solid topology API, status/volume/area, watertight Boolean operations in eventual audited core; header-only math and quaternion helpers source |
| glTF-Transform | 8 TS implementation files (local imports closure), root/package MIT notices | 18cd42c548ffce8b7697fada34bd334816a86c33 | weld equivalent complete vertex tuples, compact indices, deduplicate document resources, clean repeated-index degenerate triangles, count vertices and bound assets |

Limitations: Manifold's Boolean functions are declarations in this slice and need native library build/link or audited WASM; no full topology code/runtime. Its glTF-I/O code was not copied because it imports network helper and further dependencies. glTF-Transform utility closure requires @gltf-transform/core, ndarray-pixels, and type-only ndarray/extensions; their licenses/security must be checked at the versions eventually installed. Embedded third-party notices in Manifold math.h/linalg.h remain intact. No tool has been executed or benchmarked here.

## Integration plan: a reusable offline asset factory, not a per-frame cost

1. **Source/descriptor**: produce an immutable asset request from the Dot director (primitive, CAD, real imported model). Units and scale explicit; record input asset provenance and SHA. Original procedural Three.js geometry path remains available when a candidate isn't qualified. Never silently replace a requested object after a Boolean or optimization failure.
2. **Topology stage** after source certification: export mesh descriptor into a dedicated isolated worker once. Manifold(mesh).Status() / IsEmpty() / NumTri() / Volume() on closed solid parts and GetMeshGL() after BatchBoolean or Simplify. An intentional open surface, decal or liquid visualization must be labeled and excluded from closed-solid tests, not forced into an arbitrary solid. Reject failed/error results rather than rendering corrupt assets.
3. **Optimization** after certification: pass legal assets through weld, compactPrimitive, cleanPrimitive, dedup. Count vertices/indices and compare bounds before/after. Do not conflate triangle-index cleaning with guaranteed manifold topology, zero-area detection, or duplicate triangle elimination. Weld only matching full vertex tuples; retain hard edges, UV seams, per-material groups, texture and normals. No lossy simplify or quantize without separate visual approval.
4. **Cache**: hash canonical request + source digest + tool commits + transform options, emit immutable GLB with bound, units, vertex/triangle counts, topology status and output SHA. CPU build time measured separately; repeated scenes use verified cache. Feed GLB into current Three.js scene's GLTFLoader only after validation. Director may change camera/material presets without rebuilding static mesh. No optimization inside renderFrame().
5. **Quality qualification**: fixed object, camera, light, resolution and seed. Compare unoptimized and candidate using six canonical directions (±X, ±Y, ±Z), plus macro reveal; silhouette IoU, bounds deviation, material-group/UV preservation, vertex/triangle count, CPU wall/RSS, render-frame timing. Use exact visual review for hard-surface products; ensure no extra or missing holes. This defines future measures, not claimed results.

## Validation cases before promotion

* Closed cube/cylinder and cube with cylindrical bore: valid topology; dimensions/volume compared with reference and expected analytic approximation; bore stays open visually.
* Two disconnected solids: explicitly expected component count; no false merging.
* Open surface and boundary-gap model: legitimate open-surface exception only when declared; otherwise rejected.
* Repeated vertex index and zero-area face: cleanPrimitive handles only repeated indices, so a separate numeric area check is required. Duplicate triangles need their own check.
* Multi-material object and UV seam: no appearance regression after weld/dedup.
* Cache replay: identical geometry recipe and pinned tools -> same output identity or documented nondeterministic stage; invalid/missing dependencies fail before rendering.
* Renderer benchmark: 60 frames @ 1080x1920, 30fps CPU with equal visual content, then complete reel. A small model is not automatically faster; collect actual CPU wall-time, RSS, raster QA and visual evidence. Store quarantined rejection to isolate affected asset only.

These steps extend functionality without requiring stable engine changes, unsafe downloads, paid tools or public repository edits. Source files remain quarantine; after independent dependency/source review, runtime proof in isolated sandbox and A/B visual review must precede promotion.

## Permanent inventory gate
Run `python -B verify_quarantine.py` (exact source/manifest identity) and `python -B -m unittest -v test_verify_quarantine.py` from this directory. Five tests cover legitimate inventory, missing, same-size mutation, extra/symlink, and traversal/manifest mutation. This does not execute the quarantined code.

# Narrow PBR studio preset / rig
Independent reusable module, no Filament runtime/shader, no external downloads. Reuses the existing safe shared camera plan and same D geometry, normal textures and lens framing.

- Steel uncoated conductor metalness exactly 1, no anisotropy, muted normalScale .115; independent seeded 128² scalar roughness map 65,536 bytes, not derived from original micro-normal map. Base roughness .43 multiplied by map 232–238/255, effective approximately .391–.401.
- Ceramic uncoated dielectric metalness 0, IOR1.5 (normal-incidence F0 .04), matte roughness .65, normalScale .28, no transmission/clearcoat; no painted color texture.
- 128 PMREM reflection rig: long bright warm softbox, broad fill, overhead strip, cool rim and dark flag. All actual environment lighting; no baked highlights, no new expensive transmission pass. One new PMREM at setup, prior environment disposed (in this comparison D's initial setup is intentionally reused then revised, not a single optimized factory startup).

## Verified pair
3/3 standalone tests PASS: IOR/F0/material boundaries, seeded independent map bounds and deterministic bytes, material-only geometry and transform preservation. Two newly captured frames both exact frame59 at 30fps (1.9667s), 540×960, same D mesh and shared camera plan, no page errors. All 61 analytical camera samples still safe (X −.690/+ .683, Y −.254/+ .235 NDC). Combined material and PMREM rig changed together, so individual aesthetic effect cannot be attributed independently.
 
| candidate | Init wall ms | Cold seek+PNG ms |
|---|---:|---:|
| Fresh D | 927.144 | 2034.455 |
| E PBR studio | 732.590 | 2463.870 |

Cold still E +21.1% elapsed seek+capture in this single sequential observation, not controlled repeat or warm throughput. No full reel or encoding measurement.

Manual review: E metal gains much stronger dark/light contrast and deeper body, slightly warmer matte ceramic; steel now reads darker machined metal, but the ceramic is still rather smooth/simple and product framing conservatively small. No photo-real quality claim. A rough rectangular crop metric supports the visual change (includes a little background, not a hero segmented mask): steel x85 y480 w205 h119 grayscale mean/std D128.68/44.56, E104.98/50.32; p10/p90 D84/199, E55/187; ≥250 luminance 0% in both. Ceramic crop x299 y368 w156 h207 D184.18/42.32, E172.98/43.15; p10/p90 D83/214, E72/205; ≥250 0%. Metrics are from FFmpeg grayscale raw pixel analysis, not human quality or material verification.

Verdict **PASS_PRESET_CONTRACT_AND_STILL / HOLD_PRODUCTION**. D/E still illustrative product visual, not premium close-up. Keep E as refinement direction; next use closer but analytically safe camera/individual object detail, repeated warm timings and isolated knobs. Do not merge into stable engine. A/B/C/D evidence untouched.
 
Replay from toolkit root:
```bash
node --test core/pbr-studio-lab/presets.test.mjs
E=../dot-recovery/studio/dot-reproduction/live-engine/dot-studio-source
R=../recovered-runtime
node core/pbr-studio-lab/bench-pair.mjs "$E/tools/givemotion/package/src/render.js" "$R/chromium-141/chromium" material-surface-refined-demo.html pbr-studio-demo.html /tmp/dot-pbr-studio
```
Portable original comparison (D left / E right) evidence/compare-59.png 191360 bytes SHA256 8cc15fa00ab7677759771fd8b24a7eb8bdbc99205a40b205608e09d156c165dd; evidence/measurements.json SHA256 570b6d4a1c704b2636bcde2fc43cbea051780ea1f767e18f1db7c2b7975f640b. Full individual PNGs only /tmp.

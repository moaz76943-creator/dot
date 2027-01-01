# Revised detail preset — preserve prior negative control
Same physical mechanism/kinematic states, shared solver, source/destination transfer points, same 3 captured times. Changes only to isolated local lab instance, no previous rig files/geometry evidence altered.

## Correct actual flaws
- Dock top z-fighting: original dark cylinder top coincided with steel cap top. Lower dark body height by .036 world units to steel cap underside, leaving exact original payload contact surface at h. Nonessential geometric overlap removed; original load path unchanged. Test checks body/cap mating.
- Hard cyclorama edge: expand prior continuous sweep geometry by x4/y4/z2, floor stays at y=0. No painted background.
- Cropped dock fragments: endpoints optical shift ±.20 NDC, no hiding/geometry deletion; middle selects actual wrist + held load rather than entire elbow region and uses nearer camera. Evaluated combinations of yaw/pitch analytically and chose yaw30/pitch−5 (no partial docks). This makes the critical grip clear; other arm portions may be intentionally cropped. The source and destination appear fully in relevant endpoint shots.
- Shared camera-lab solver/adapter and exact vertex projections for 61 sample frames. 4/4 new standalone tests pass in addition to previous 5. All essential clipping and safe violations zero. 81 inactive-dock/frame cases fully outside screen, 0 partial cases; inactive docks stay real in scene. Nonessential geometry clipped counts: source 17,409/186,102, mid89,159/177,240, destination16,580/177,240; mid deliberately crops nonessential upper/base parts as close detail. Counts are vertices, not screen pixel area.

## Occupancy and inspected evidence
Same semantic selected geometry used to compare original, prior detail and revised, all 61 samples. Mean projected bbox width/height:
- Source .432/.213 → .555/.317 → .555/.317, shifted to exclude distant dock; critical payload and complete mechanism visible.
- Mid wrist+load .108/.073 → .252/.173 → .581/.363. Revised width x2.31, height x2.09 over same selected geometry of prior detail; actual frame shows the vacuum connection and machined wrist. Mid camera distance 1.852.
- Destination .456/.228 → .558/.328 → .558/.328, shifted to exclude distant dock, preserving release.
Raw values and 61 per-frame crop/occupancy records in evidence/refined-projection.json.

Three actual 540×960 stills at frame5,32,57 visibly reviewed at same moments as negative prior. Dark backdrop edge gone. Radial coplanar top artifact gone. No cropped unrelated dock fragment, no selected object clip. Wrist/payload in close frame substantially larger and visually communicates lift; lower base/arm enters from bottom intentionally, no text or arrow. Endpoint poses still somewhat small, visual polished enough for engineering illustration but simplified geometric/hard-surface model, not cinematic reference quality. No dynamic occlusion/full-motion playback or physics validation/real safety proof, no render throughput measure. **PASS_TESTS_AND_INSPECTED_VISUAL_CORRECTION / HOLD_PRODUCTION**.

Replay toolkit root:
```bash
node --test core/rig-detail-lab/refined-detail.test.mjs
E=../dot-recovery/studio/dot-reproduction/live-engine/dot-studio-source
R=../recovered-runtime
node "$E/tools/givemotion/package/src/cli.js" snapshot rig-detail-refined-demo.html --chrome "$R/chromium-141/chromium" --times .17,1.07,1.9 --scale .5 --cols 3 -o /tmp/dot-rig-detail-refined-strip
```
Original lossless sheet remains temporary, SHA256 6f38646af56993457b6c37bb86699f580fb39a1d5e894bc26064c5f10fbc6eeb. Portable review copy (JPEG, not original pixels) evidence/refined-review.jpg 61175 bytes SHA256 9eca7a4724b331fbf79ef0d70a936561bfee5da6c651724cbdd2885da2347fe9. Raw full projection JSON SHA256 dcb25bb3ad1df5926dbc143b424cd45678080ca72a815e7bd5c761ca262f81b7. Prior negative evidence unchanged, total portable evidence 212K.

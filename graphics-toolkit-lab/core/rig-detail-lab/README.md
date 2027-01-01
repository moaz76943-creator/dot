# Rig shot-specific close-detail framing lab
New isolated 3-shot camera recipe for the existing original mechanical rig. Original rig geometry, hierarchy, animation, camera, and evidence unchanged. Uses the shared camera-lab solver/Three adapter; at every exact frame solve actual intended mesh AABB and center for a fixed shot orientation; choose maximum safe distance within shot to avoid breathing, track actual center. Explicit deterministic hard cuts at 0.7/1.367s, not camera motion for its own sake.

## Framing contract
- Shot 1 source acquisition frames 0..20: complete arm/base, source dock/payload. Shot 2 lift/transfer close detail frames 21..40: elbow/wrist/payload, angle intentionally reveals side of lifted part, not all docks/whole arm. Shot 3 destination release frames 41..60: complete arm/base, destination dock/payload. Nonessential distant dock may be partly outside frame intentionally. Geometry still exists; this is reframing, not object removal.
- All 61 analytical samples checked actual projected mesh vertices. Essential selected geometry inside declared safe zone in every frame: clipped 0, unsafe 0; all geometry counts reported separately (includes vertex duplicates and occluded parts, not pixel area).
- 5/5 new tests cover frame/shot ranges, constant shot distance, random-seek projection repeat, semantic scope, and projected essential containment + occupancy. Original rig unchanged.
- Actual projected mean essential width/height as fraction of frame (not segmented pixel area):
  * source baseline .432/.213 → detail .555/.317 (~1.29× width,1.49× height); distance 6.194.
  * transfer baseline .228/.102 → detail .533/.221 (~2.34× width,2.16× height); distance 3.908.
  * destination baseline .456/.228 → detail .558/.328 (~1.23× width,1.44× height); distance 6.247.
  * All-geometry clipped vertex counts 12,244/186,102 source; 9,930/177,240 transfer; 11,592/177,240 destination. They belong to nonessential geometry by verified essential zero counts. Intentional crop must be reviewed; raw 61-frame values in evidence/projection.json.

## Actual visual review: HOLD
Three actual 540×960 browser stills at same frames 5/32/57 as original rig, reviewed. Closer transfer shot indeed reveals grip/joint detail, with clear lifted puck and distinct arm articulation; endpoint shots show pickup/release on the relevant dock and subjects notably bigger than the original. However, the oblique middle camera exposes a large dark sweep/backdrop edge at upper left, and shows star/spoke-like artifacts on the dock top (likely coplanar pedestal cap z-fighting). Distant dock fragments in endpoint shots and lower edge of closer shot create distracting partial shapes. **Pass analytical essential framing; fail visual polish/HOLD production.** This is not cinematic ad equivalence. Next narrow fix: isolated scene sweep extension/infinite backdrop and offset coplanar dock top faces; use semantic shot design to avoid stray cropped dock fragments; verify visually. No such patch claimed tested. No full rendered video, motion playback, or throughput claim.

Replay from toolkit root:
```bash
node --test core/rig-detail-lab/detail.test.mjs
E=../dot-recovery/studio/dot-reproduction/live-engine/dot-studio-source
R=../recovered-runtime
node "$E/tools/givemotion/package/src/cli.js" snapshot rig-detail-demo.html --chrome "$R/chromium-141/chromium" --times .17,1.07,1.9 --scale .5 --cols 3 -o /tmp/dot-rig-detail-strip
```
Original lossless 3-frame sheet 259286 bytes in /tmp/dot-rig-detail-strip/sheet.png SHA ce2d62c56af8610388d2fe2add26d6e45d0871c6e26880225b1ebf6ca85973af. Portable review copy compressed JPEG evidence/sheet-review.jpg 67550 bytes (not original pixels), SHA 83bf9650661350eb2638fdaefa34060c7d1718cb435aee1cb9a1165deb683613. Saved evidence stays <250KB.

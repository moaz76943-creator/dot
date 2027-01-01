# Arc-length path integration proof — 2D vector + 3D carrier
Original example using the existing immutable cubic path LUT (`../path-lab/path.mjs`) and shared Three.js renderer; no Lottie/extra vector engine. A stylized glowing carrier traverses a physical conduit, source illumination falls; the receiver lights and its rotor begins only upon arrival. This is a visual explanation of a generic signal transfer/activation, **not literal electricity, electron speed, current behavior, or a physical simulation**. The viewer can see cause (arrival) and effect (receiver change) without arrows/text/humans. 

- 2 continuous cubic curves, immutable 98-row LUT (48 samples per segment + 1). Fixed tube generated once, 64 longitudinal segments, 10 radial on outer conduit and 8 inner.
- `flowState(t)` uses absolute time, exact arc-length seek and a defined activation at 1.36s. `strokePath()` reveals the already sampled path to the **same exact moving endpoint**, projected every frame through current 3D camera; no accumulated animation state. SVG draws projected 2D stroke in front; world carrier uses same XY position. It is suitable only for a clear unobstructed front-side path; it is not a general depth-tested overlay/occlusion solution.
- `makeFlowModule` exposes `seek(t,camera)`, fixed geometry stats, cleanup. `flow.test.mjs`: 4/4 additional integration tests verify immutable LUT, out-of-order seeks, actual activation not before arrival, shared vector endpoint at 61 frame samples, repeat of projected SVG geometry, disposal. Original numeric path 9/9 passed again.
- Visual check of first audition found conduit entering center of lens/rotor, obscuring the face. Moved devices by tangent offsets (rather than changing path or state) to put conduit at side ports; rechecked three actual captures.

## Reproduce and visual evidence
From toolkit root:
```bash
node --test core/path-lab/path.test.mjs core/path-visual-lab/flow.test.mjs
E=../dot-recovery/studio/dot-reproduction/live-engine/dot-studio-source
R=../recovered-runtime
node "$E/tools/givemotion/package/src/cli.js" snapshot path-flow-visual-demo.html --chrome "$R/chromium-141/chromium" --times .17,.83,1.77 --scale .5 --cols 3 -o /tmp/dot-path-flow-visual-final
```
Final true captured 3-frame strip collected at 0.17, 0.83, 1.77s. Frame 1 source on and moving light starts; frame 2 carrier and reveal aligned on visible conduit, target not lit; frame 3 carrier arrives, track filled, target lights and rotor angle changed. No cropped object observed. Target activation also tested numerically. Side ports improve readability; industrial housing still stylized and static environment, simple metal PBR not photorealistic. Need independent moving review before confirming no jitter throughout clip; three stills alone don't prove every frame. No full reel and render throughput not measured.

Final verdict **PASS_INTEGRATION_TESTS_AND_VISUAL_STILLS / HOLD_PRODUCTION**. Portable original compact strip evidence/three-frame-strip.png (237,309 bytes), SHA256 42badca6a38161179abad8763ad838d47f4e4e185975a46ee0038fcf7f8ccd7b. Remaining individual captures only in /tmp.

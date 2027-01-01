# Controlled raster proof of the camera adapter (PASS limited)

Original adapter.mjs applies the existing frozen camera plan to Three PerspectiveCamera: position, up, lookAt, FOV/aspect/clipping, then off-axis projection entries [8] and [9] with opposite sign to opticalShiftNDC, recalculates inverse, updates world matrix. It rejects any pose marked unsafe. No production registration, no upstream quarantine import, and no full reel.

Actual capture: existing trusted Givemotion render runtime, local Chromium 141 and existing vetted Three module. Source demo and the two vetted modules were copied to an isolated /tmp stage; no external asset downloads, package installs or new Chromium flags. This is a 540x960 capture of the nominal 1080x1920 scene at scale 0.5. Input is a compound product-housing silhouette (wide base, tall cylinder, smaller rectangular body) translated 2.8 units right and 0.1 up. Flat ID colors are intentional: clean deterministic green subject versus dark background, no postprocessing, shadows, hidden pixels, cropping, people, or text. This is a camera framing experiment, **not** a beautiful cinematic-product reel.

Three actual planned stills and three fixed-camera controls at frames 0, 30 and 60 were captured. Fixed control uses the initial planned camera transform and lens unchanged; scene displacement and geometry identical, only camera motion differs. Initial A/B PNGs are byte-identical. Actual stills remain in /tmp/dot-camera-visual-proof; evidence.json keeps their SHA-256, bbox and measurements. Both end stills opened for visual inspection: planned shows the whole compound silhouette; fixed visibly clips it at the right border.

Independent PNG scan (verify_pixels.py) uses actual RGB pixels, distinguishes exact subject/background colors, computes inclusive pixel bounds and safe margins. It does not modify images. For every planned sample, projected AABB computed independently from Three Box3 and actual camera projection contains all measured raster subject pixels (1.5px rounding tolerance), and all image pixels remain within the safe region. Planned analytic corner x/y coordinates match actual Three x/y projection to <4.45e-16 across the three sampled times. Safe-zone crop [0.08,0.10,0.92,0.82]. Results at actual 540x960 capture:

| Frame | Planned pixel extent x | Minimum actual subject margin | Fixed pixel extent x | Fixed result |
|---|---:|---:|---:|---|
| 0 | 80..430 | 36.8px | 80..430 | Same start |
| 30 | 68..435 | 24.8px | 234..539 | Raster right edge clipped |
| 60 | 58..449 | 14.8px | 377..539 | Raster right edge clipped |

Fixed frames 30/60 breach the requested safe region by 43.2px; predicted projected corners extend beyond normalized x=1 (1.088 and 1.348). This isolates the camera plan's benefit on this deliberately adversarial trajectory. It does not prove all scenes safe, actual continuous 3D object bounds, caption or UI interactions, occlusion, artistic composition, or performance/product quality for full videos. No extrapolation from three frames to all possible content. Revalidate after transforming object geometry and sample every actual output frame.

Reproduction from graphics-toolkit-lab root:
    E=../dot-recovery/studio/dot-reproduction/live-engine/dot-studio-source
    R=../recovered-runtime
    node core/camera-visual-lab/run-stills.mjs "$E/tools/givemotion/package/src/render.js" "$R/chromium-141/chromium" /tmp/dot-camera-visual-proof
    python core/camera-visual-lab/verify_pixels.py /tmp/dot-camera-visual-proof

The experiment reuses the existing local runtime; no new sandbox/security certification is claimed. If the runtime fails its safety or dependency checks in another environment, stop that experimental route.

# Optional endpoint recurrence advisory
Original local diagnostic for a similarity window already flagged by an existing freeze gate. A still image, gradual motion, cyclic movement returning toward its start, compression noise, and camera changes can produce similar endpoint scores. The existing gate and its threshold stay authoritative: **this does not clear any HOLD**.

Supply an already decoded, bounded 3D NumPy array of grayscale uint8 samples, actual timestamps, a director-declared subject rectangle, and a separate fixed textured background rectangle. Rectangles use integer pixel-edge coordinates (x0,y0,x1,y1). A window must contain 5–120 samples over 0.4–3 seconds with gaps at most 0.2 seconds; no interpolation, missing-frame recovery, file I/O, or decoder is included. Select both regions before interpretation; avoid captions/overlays and subject intrusions into background.

The tool compares absolute code-value differences from the start and each consecutive sample in both regions. Exact ROI hashes only establish decoded-region identity and are not evidence of motion alone. Synthetic advisory thresholds require both average difference and the fraction of meaningfully changed pixels; at least two intermediate excursions and two supported path steps are necessary for recurrence. A textured stationary reference is necessary to reduce camera/background ambiguity. Low reference texture/change, absent reference, unstable timing or lack of support prevents a positive inference. A camera-only movement can be confounded with object motion; this tool does not register frames or establish camera movement. Reuse an independent alignment diagnostic when needed.

Result classes: STAGNATION_SUPPORTED_IN_DECLARED_REGIONS (exact identity in both supplied ROIs throughout); RECURRENCE_SUPPORTED_INTERMEDIATE_VISUAL_CHANGE (meaningful within-window subject change with near-returning endpoint and stable textured reference); INCONCLUSIVE; or NOT_APPLICABLE_UNFLAGGED. A returning event is not proof of a periodic physical cycle, uninterrupted motion between samples, a valid action, or audience comprehension. Small real motion and compression/jitter can remain inconclusive. These fixed synthetic thresholds are not a universal perceptual standard. Optional numeric source pose samples are reported as corroboration only, never used to determine status. No status implies production readiness or overrides any existing gate.

## Synthetic API example

    from test_recurrence import fixture
    from recurrence import diagnose
    frames = fixture([0, 3, 6, 9, 12, 9, 6, 3, 0])
    report = diagnose(frames, [i/10 for i in range(9)],
                      (8, 8, 52, 48), (56, 8, 76, 48))

Run python -B -m unittest -v test_recurrence.py for wholly synthetic static, returning movement, local compression-like noise, tiny jitter, camera-only translated texture, weak reference, isolated glitch, nonreturning movement, timing/input validation, and pose-only nonproof. No real production measurements, private captures, filenames, source hashes or local audit receipts are distributed.

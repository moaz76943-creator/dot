# Optional critical-feature visibility diagnostic

Original local NumPy utility for a director-declared feature in a trusted decoded RGB frame. A motion check or bounding-box fit cannot establish whether a small detail is distinguishable at phone size. This tool measures local image evidence, not comprehension or creative quality. It is an optional advisory, not a release gate.

Inputs: RGB uint8 9:16 (1080x1920, 540x960, 270x480 or 180x320). Supply an integer evidence rectangle and a pair of endpoints for a known critical cross-section. Choose 270- or 180-pixel playback width. Exact integer-area downsampling and sampling of three parallel cross-sections give preview width, weighted luma in the feature and adjoining bands, contrast and spread. `edge_mode="both"` requires two local boundaries; `edge_mode="one"` considers either. Default width 3 pixels and luma difference 12 are synthetic advisory thresholds, not a universal perceptual standard. The optional separate nonoverlapping reference rectangle measures luma similarity with another declared surface; default difference 25 is an independent advisory because shadows, material and reflections can all affect it.

The output can flag insufficient context or weak support, or report local feature evidence. It never declares creative approval or a production PASS. A missing probe is `NOT_APPLICABLE`. If a visual detail is important, choose an appropriate macro composition and inspect the actual result; do not infer comprehension or physical correctness from contrast alone.

## Synthetic usage

```python
import numpy as np
from feature_visibility import diagnose
frame = np.full((960, 540, 3), 35, dtype=np.uint8)
frame[340:352, 120:400] = 220
result = diagnose(frame, (120, 250, 400, 500),
                  ((270.0, 340.0), (270.0, 352.0)),
                  target_width=270, edge_mode="both")
```

`python -B -m unittest -v test_feature_visibility` runs the wholly synthetic implementation checks. Use genuine independently reviewed source frames only in local work; this public package contains only source and synthetic tests. No private asset, timing, frame measurements, source fingerprints, model inference, rendering, generation, publication, or audience proof.

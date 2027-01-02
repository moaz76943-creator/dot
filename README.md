# Dot Studio Open Tools

Optional original source modules for flexible reel editing and studio work. Choose a module only when it improves the intended scene or workflow. This independent source tree contains generic implementations, documentation and synthetic tests, not production footage, internal audit reports, private measurements, credentials, or publishing machinery. It does not replace any existing production branch.

| Module | Function | Local check |
|---|---|---|
| `integration/editor-interchange-lab` | Exact source trims, handles and frame clock as engine-neutral JSON/CSV | `python -B -m unittest -v test_edit_interchange` |
| `integration/repo-nav-lab` | Compact, bounded source-file symbol navigation, for a trusted explicitly selected Git commit | `python -B -m unittest -v test_repo_nav` |
| `integration/feature-visibility-lab` | Optional director-specified local phone-size detail evidence; not creative approval | `python -B -m unittest -v test_feature_visibility` |
| `integration/motion-rehearsal` | Optional sampled global and subject motion, pre-cut quiet risk; not quality approval | `python -B -m unittest -v test_motion_rehearsal` |
| `integration/segment-checkpoint` | Resume only verified, finalized native render segments; optional local probe | `python -B -m unittest -v test_segment_checkpoint` |
| `integration/shot-beat-advisory` | Declared visible-information timing and unchanged view warning before render; not creative approval | `python -B -m unittest -v test_shot_beat` |
| `integration/recurrence-advisory` | Bounded optional recurrence versus stagnation diagnosis; never clears a quality hold | `python -B -m unittest -v test_recurrence` |
| `integration/annexb-join` | Optional strict-default H.264 source and complete decoded join receipt compatibility; no execution | `python -B -m unittest -v test_annexb_join` |
| `integration/spatial-motion-advisory` | Optional sampled spatial-change extent and crop feasibility; distinct from temporal motion rehearsal, no gate override | `python -B -m unittest -v test_spatial_motion` |
| `integration/matte-leakage-advisory` | Optional pre-render source RGB, independently matching empty plate and actual alpha leakage diagnosis; no editing or approval | `python -B -m unittest -v test_matte_leakage` |
| `integration/mp4-clock-advisory` | Optional strict-default native MP4 duration receipt comparison, no remux or gate override | `python -B -m unittest -v test_mp4_clock_advisory` |
| `integration/portrait-composition-advisory` | Optional declared portrait focal/hero/feature rectangle geometry; no image analysis or creative approval | `python -B -m unittest -v test_portrait_composition` |
| `integration/caption-outline-advisory` | Optional independently authored fill/stroke and actual RGB evidence; no threshold adjustment or release approval | `python -B -m unittest -v test_caption_outline` |
| `integration/libass-layer-receipt` | Optional future original ordered layer receipt vs exact native stock baseline; no native tracing or release approval | `python -B -m unittest -v test_libass_layer_receipt` |
| `integration/ass-endpoint-advisory` | Optional exact rational vs modeled ASS endpoint proposal, requires original measured event activity; no automatic repair | `python -B -m unittest -v test_ass_endpoint` |
| `integration/matched-state-advisory` | Optional aligned before/after localized change with independently declared textured controls; no identity, motion or creative approval | `python -B -m unittest -v test_matched_state` |
| `integration/forced-alignment-advisory` | Optional known-transcript raw alignment receipt versus independent annotation and sample clock; no audio analysis, model or automatic repair | `python -B -m unittest -v test_advisory` |
| `integration/caption-atom-ledger-advisory` | Optional explicit display-to-spoken atom mapping with raw observed ranges; no pronunciation inference, caption writing or approval | `python -B -m unittest -v test_advisory` |
| `core/macro-stage-lab` | Parameterized continuous backdrop geometry for a Three.js scene | `node --test cyclorama.test.mjs` |

Run tests in each module's directory. Python modules are local-only; feature visibility, motion rehearsal, recurrence, spatial-motion, matte-leakage caption-outline and matched-state advice require a separately trusted NumPy installation. Other Python modules use the standard library. The studio geometry helper is dependency-free JavaScript and is intended for a separately verified renderer. No model API, publishing or package installation is performed by these tools. Read each module's limitations; synthetic tests are not proof of production quality or compatibility with an external editor. Retain original source and data, review real output independently, and keep credentials outside the repository.

## Separate source-only patch candidate

See `patches/caption-orthography-candidate` for a narrow, non-deployed caption tokenizer patch, exact baseline/candidate source and self-contained synthetic test scripts. It has a separate pinned dependency/font contract; the generic module test total excludes it. No local production files, runtime logs, or user media are included.

# Genuine live-studio reference cache pilot — historical render, hardened source boundary

**Historical benchmark only:** the original Dot studio was actually invoked for its oven reference
hook; no replacement renderer or synthetic stand-in. Exact native 60-frame
silent bitstream reproduced and verified again through the existing receipt
planner without a second render. This is **REFERENCE_ONLY**, not a finished reel.
The current hardened adapter has **not** been rendered after the whole-source fix. The previous benchmark and original code identity remain historical.
The existing visual gate returns FAIL for both cold and reused outputs because
a 2.0s hook is too short to judge scene pulse. Do not publish.

## Exact entrypoint and dependencies

- Local previously recovered studio: `studio/dot-reproduction/live-engine/dot-muse-repro-starter/studio.py`.
- Original lock SHA-256 `619f09be22fe6121bc3599a595b0ff709170d7d9800ffcb3eebf9b881ae7d78b`;
  original entrypoint SHA-256
  `6e70b4054c08f8c7df46bcdf34422bcdfe45a2f87be7706c37c6dcc3f29c5668`.
- The **historical** adapter copied local source and checked the original 156 LOCK entries, but did not enforce an exact inventory of all copied files. That gap is corrected below. The intended fixed commands remain **`studio.py check`** and
  **`studio.py reference oven cache-cold`** exactly. Original studio code and
  outputs remain untouched. The rendering stack uses Givemotion's existing
  native 1080×1920, 30fps, 60 frames, high/CRF14, medium, two-worker reference
  path. This is not the separate final CRF18 production contract.
- Runtime: locked Node 24.24.0, FFmpeg 7.1.6-0+deb13u1, Chromium 141.0.7390.0,
  pinned Arial fallback. Python plus existing numpy/scipy for QA. No external
  installs, network acquisition, external source execution or new renderer.
  No sandbox-bypass flag inherited or supplied; this is not certification of
  renderer process isolation. Refuse root browser invocation, missing pins,
  changed source, or unsafe environment rather than retrying.

## Use (trusted operator, opt-in, not autorun)

```sh
python -B -m unittest -v test_pilot
python -B pilot.py \
  --starter /trusted/local/dot-muse-repro-starter \
  --runtime /trusted/local/chromium-141 \
  --work /tmp/dot-reference-pilot-unique
```

The final output JSON indicates the reference reuse result, exact output
digest and separate full-reel gate HOLD. The work directory must be a new
direct /tmp child and is owned by the caller. Raw output/media remain there,
not in source or public Git. The trusted local studio source/runtime origins
must be approved before running. A path supplied by untrusted content is not
an acceptable renderer. Never enable a sandbox bypass or fetch missing tools.

## Historical actual measured pilot (old adapter identity only)

See unchanged benchmark.json for the prior exact experiment and historical-pilot-identity.json for the original committed Git blob/SHA identity. Do not attribute any measured time or renderer output to the hardened code until separately authorized and measured. Cold path renders once through
studio.py and computes an immutable proof using the existing receipt adapter;
the warm request traverses the same content/proof validation and returns the
verified cached output. Both must match the already pinned native oven
reference SHA-256 `b96a9ef691b9aeecfc96c49dbe0d325fed7209882668506df9fc4854fc87ae1b`.
The reference, cold and warm MP4 packet order and all decoded frames were
compared with the existing segment verifier (not just stream metadata).
Both clips also independently passed cadence/motion/freeze/blank checks and
failed the existing short-duration pulse gate; no bypass or quality override.

The key fingerprints all copied immutable source files, actual pinned
runtime binaries, direct renderer/codec settings, audited adapter/cache code,
Node/font observations and exact absolute frame origin. Changes to these
inputs are not eligible for reuse. The test uses a conservative absolute-clock
contract; it does not assume unrelated timeline shots can share pixels.
Separate proof and cache directories plus single-flight lock are reused
from receipt-planning-lab. Native runtime/host must remain trusted,
immutable and appropriately sandboxed. This is not cross-environment
cache equivalence.

Cold render vs warm verified hits are actual wall-clock sample measurements
for this two-second silent hook, not full-reel throughput. The studio's
audio, final mux, captions, visual quality and publication checks are not
skipped or certified. Future integration: feed only already validated
primary raw render requests with complete immutable source closure, qualified
runtime, exact frame interval and genuine callback into the same proof store;
keep misses and held results isolated, assemble and recheck final full reel
through its original review_export/QA path. Do not automatically enable this
pilot for other reference or production scenes.

Three unit tests cover linked roots, existing outputs and unrecognized studio
lock refusal without launching a renderer. Original adapter glue and tests
are covered by the toolkit performance MIT license; upstream original local
runtime is not copied into this source directory or redistributed.


## V10 whole-source trust correction — current code unrendered

The prior adapter's LOCK only covered 156 entries while it copied 264 files. The new source guard uses the committed public **dot-recovery commit 5e78f51a8851f723c7ca23572a35cebc38cbac23**, exact subtree `studio/dot-reproduction/live-engine/dot-muse-repro-starter`, and a bundled whole-source manifest with a compiled SHA-256 pin:

`a5096b43c8e6beb596414d3768bbd68f8e7cd9a0e903aa4203d7eb6eed3e3901`

The manifest lists **264** copied regular blobs, 47,235,646 bytes, and every relative path, Git blob SHA, exact Git mode, file size and SHA-256. Excludes one exact top-level `jobs/` output subtree (20 committed output entries / 28,737,472 bytes never copied); no arbitrary ignored directories. The source must match actual committed bytes and modes before work creation or copy. Extra/missing files or directories, source-like injection inside former .cache/__pycache__/nested jobs, wrong size/mode/hash, symlinks and special entries are rejected. Root jobs, if present, are never copied or imported, have bounded total count/bytes and only known output filenames in validated job ID/review directories, no hidden/source-like/executable files or links. Copy uses only declared paths and verifies bytes before writing each new target; independently inventories source and destination again. The original LOCK SHA and all 156 entries remain verified as a subset of this exact whole closure. No caller-supplied trust pins or alternate checkout trust is accepted.

The derivation helper reads existing local Git objects from a fresh no-remote metadata view: the historical recovery clone is partial, so its remote config is not used, all transports are disabled and lazy fetch is forbidden. Every copied blob is independently checked against both Git SHA and SHA-256. Missing objects are HOLD, never downloaded. Regenerate for comparison only (do not replace pin without independent review):

`python -B derive_trusted_manifest.py /trusted/local/dot-recovery > /tmp/manifest-candidate.json`

Runtime checks require the six exact browser/SwiftShader files with pinned SHA, size and mode and verify the matching committed runtime lock. The optional known pinned SwiftShader tar is inert and not copied; the previously observed empty mode-700 locales directory is omitted if present and must remain empty if generated in the private runtime. No other runtime extras. Existing observed Node/Python/FFmpeg/ffprobe hashes and currently reviewed local fc-match hash are pinned before any studio command; font hash checked against unchanged LOCK. Verify private source/runtime and host pins again before fixed commands and cache requests. Host OS utilities remain trusted; these checks do not certify arbitrary external runtime safety or replace browser sandbox. The cache closure binds the new source manifest, guard, adapter and actual runtime identity. Old pilot output has not been re-rendered under the new key.

Actual read-only preexecution verification: `preexecution-verification.json` — 264/264 source entries, 156 legacy lock, six browser files and five host binaries verified in 1.059s; **zero studio commands, zero render, no runtime copy**. `test_pilot.py` 13/13 negative/fixture tests PASS; exact source fixture and tiny runtime copy exclude outputs, extra injected .py/ignored data, changed same-size non-LOCK file, missing file, mode, symlink/FIFO, tampered manifest, malformed/extra runtime and no-copy-before-guard tests all reject. Actual benchmark.json unchanged (old measured adapter). No new visual generation without separate root verification.

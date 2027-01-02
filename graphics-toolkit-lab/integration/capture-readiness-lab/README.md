# Capture-readiness lab (not integrated)
**HOLD_RENDERER_INTEGRATION**. A narrow pre/post capture-state assertion for trusted deterministic scenes, using the existing Givemotion Page API. No vendor/runtime modifications, no alternative renderer. The isolated synthetic native proof below launched the existing pinned browser exactly once; the unit suite remains mock-only. This repo-safe source uses only Node standard library; no dependency adds.

## Evidence and diagnosis
The actual HDR comparison telemetry recorded requested frame 15, seconds .5, observed state.frame 0 (5,037.003 ms combined), then requested frame 59, observed state.frame 59 (626.224 ms). Both were recorded after capture; no pre-capture observation. Browser errors were empty. The old benchmark checked only finite state.radius, not equality with the requested frame; it wrote the misnamed image. The exact original observed mismatch proves invalid frame attribution, not exactly when the asynchronous state became stale or what the PNG pixels represented. Timing comparison was cold vs warm, not a throughput benchmark.

Reviewed current renderer browser.js SHA256 f241d72b4ca8c7d07e318f3f228eaf8edee862c24df49b52b3c3f837877add43: Page.seek(t) evaluates gm.seek(t) and may reopen/reseek; Page.capture(format, quality) uses beginFrame or screenshot; Page.evaluate(expression,{timeoutMs}) returns by value, may tick compositor in beginFrame mode. Private exact measurement SHA256 6f3ef2e9742fb59016b3d46db6542e9b33afe14cf7618d82c246020dfda95845; benchmark SHA256 a2a3a54bf46e128d5734a916bb91f9b36c29ea1a630367607ff2035961a677c3. No private inputs or video included.

## Proposed scene/driver integration, only after review
Scene owns a fresh render revision, incremented synchronously **only after the expected integer frame has actually been applied/drawn**. Publish the state tuple atomically, not merely at seek start. Example (illustrative; not executed):
```js
let revision=0;
function render(t) {
  const frame=Math.min(totalFrames-1,Math.max(0,Math.round(t*30)));
  applyAndDrawScene(frame);
  window.DOT_CAPTURE_STATE=Object.freeze({frame,revision:++revision});
}
render(0);
window.gm.onFrame(render); // only after onFrame is genuinely present
window.SCENE_READY=true;  // only after required assets, draw and callback registration
```
An async scene must finish/await those steps before setting ready and publishing revision. Do not just echo the requested frame. If setup/error/reload invalidates the scene, clear ready and discard guard/page. The old cup scene publishes DOT_CUP_STATE, not this revision contract; no compatible fallback is assumed.

Driver, where it already owns the only access to its trusted page:
```js
const g=createCaptureGuard(ctx.page,{totalFrames:60,fps:30,timeoutMs:15000});
const {buffer,receipt}=await g.captureFrame(15);
await saveAfterSuccess(buffer,receipt); // atomic caller-owned persistence, not part of lab
```
Guard waits for readiness before seek, requires exact requested frame and a fresh revision **before** calling capture, and requires matching ready/frame/revision **after** capture before yielding bytes. Same-frame repeated seek must still commit a fresh revision. Out-of-order absolute frame commits are allowed; history-dependent scene reopens with reset revision fail closed and must be owned by a new separately initialized guard/page, not ignored. Timeout, errors, stale tuple or drift poison the guard; discard/close page and do not write the rejected screenshot. Since promises cannot cancel in-flight browser calls, caller owns cleanup and must not reuse page after timeout. Deadline is cooperative host time, not a hard process kill against a blocked event loop. Exclusive page ownership required; direct page access outside guard defeats contract.

This verifies state attribution, not pixel fidelity, semantic accuracy or actual compositing correctness; malicious/untrustworthy scene can lie about state. Monotonic revision and fresh commit must be independently implemented correctly. Motion blur, static-frame cache/reuse, warmup and history-dependent pages are not supported by this narrow guarded path. It deliberately does not change their production handling. No claim of fixed current renderer, valid HDR stills, speedup, or production certification.

## Tests
`node --test test-capture-readiness.mjs` (Node 24.24.0). Mock-only tests cover observed mismatch, async readiness, repeated and out-of-order seeks, stale revisions, concurrent calls, pre/post drift, timeouts, invalid states and missing legacy revision. A future separately authorized native check should compare actual requested frame 15/59 state + screenshot with independent known-frame image; do not reclassify old f15.

## Native proof (synthetic only)

One authorized isolated native Chromium 141.0.7390.0 run used the exact guard SHA and existing pinned renderer. Requested f15 and f59 returned observed f15 (revision 2) and f59 (revision 3), respectively. The scene committed after a real WebGL draw and pixel readback. Independent local FFmpeg/ffprobe decode verified each complete 540×960 image with 0/518,400 pixel differences against the analytical expected raster; 36,000 pixels changed between the two captures. Guarded calls took 141.952ms and 90.033ms, respectively, after 486.883ms context initialization. This is not a meaningful throughput benchmark.

See `NATIVE-PROOF.json` for proof hashes, precise timings, scene state and scope. No actual PNG, code from the runtime, raw receipt or absolute local path included. This confirms the specific synthetic native adapter only. The HDR frame mismatch remains HOLD; production integration still HOLD. No retesting or relabeling of failed HDR footage.

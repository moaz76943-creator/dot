# Resume checklist
A compact one-direction job pipeline: allocated topic -> validated source/recipe -> native hook -> actual review -> full raw -> audio/ASR/captions -> exact review export -> human/integrity review. Keep independent tasks read-only or exclusive to one job; one active render lane. No inter-agent discussion loops. No automatic Claude or API calls. No remote.
At every successful stage write a receipt or checkpoint containing topic/job ID, exact input and output SHA256, evidence file, status, blocker, one next action. Use existing immutable review_export stage reuse only where inputs and recipe/source match. If interrupted, check existing job/receipt and exact hashes, don't restart completed render just for a new session. Preserve HOLD and rejected. Sensitive local asset, audio and project directories ignored by git.

## Executable recovery and single lane (v2)
Use the same explicit verified runtime and dependency directory as the job:
    python studio.py --runtime-dir /verified/chromium-cache --deps /verified/qa-deps recover --job ID-hook --recipe studio/projects/ID/recipe.json
For prior full raw add --full; for a synthetic demo omit --recipe. A verified
CACHED_REVIEW_ONLY_HOLD returns existing raw SHA, exact QA status and no render.
It does NOT mean fresh decode or creative/rights approval. Receipt version v2
binds recipe bytes/asset hashes or demo source, dimensions/frames/renderer source
lock and wrapper/receipt module, actual six Chromium files, Python/Node/FFmpeg/
ffprobe binary SHA and version, selected NumPy/SciPy directories, staged tree,
and exact raw+QA+render/QA log+input-receipt hashes and byte lengths. System
dependencies without explicit trusted --deps are not qualified for reuse.
This identity is a local cache check, not signing, authorization, OS/driver or
all transitive library reproducibility proof. Self-consistent malicious changes
to all independent files are out of scope; don't trust unverified receipts.

Linux advisory flock on studio/jobs/.render-lane.lock serializes cooperating
wrapper processes across job IDs. Do not delete/recreate the lock while work
exists. An exclusive .render-lane.active marker is created before native stage
work. It is cleared only with the held flock and a preserved immutable result
or known isolated failure receipt. A known prelaunch validation failure can
release its marker; after subprocess launch the wrapper uses Linux child
subreaper ownership and waits for direct/adopted detached descendants to be
absent before accepting a normal synchronous exit (even nonzero). This is
important because the pinned browser launches detached children. Interrupted
or timed-out commands, living/adopted descendants or other uncertainties
retain the marker and block later render/reuse. Never automatically clear an
uncertain marker; no automatic retry or launch. Operator must first
independently establish that no previous child renderer is running and inspect
the blocked job, preserve evidence and use normal approved recovery procedure.
Do not bypass it. A QA HOLD with complete valid raw/receipt is safely sealed
as HOLD and lane released, never marked release-ready. A missing/legacy
receipt, missing input-receipt, changed plan/runtime, staged tree or output
returns HOLD; only explicit new approved work can create a fresh job ID.
Read-only inspection without runtime: python studio.py status --job ID-hook
reports a moving lane/job/receipt snapshot only, not proof of process absence.
Unsupported non-Linux hosts receive a readable HOLD for the lane rather than
an import crash; no alternate locking fallback.
The prior actual 60-frame demo has legacy receipt and is correctly rejected
for cache reuse by this strict rule; no relabeling or rerender performed.

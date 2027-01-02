# Secondary studio compact source navigation
Compact local source navigation, original code.
Read-only local code symbol map: exact committed, explicitly reviewed public
source paths only. No code execution, source body/default/literal/comment in
output, source discovery, model provider, network, hook, telemetry, or RTK.
License preserved.

Allowed exact root studio.py/job_receipts.py, or bounded source paths under
engine_snapshot/engine, engine_snapshot/qa, graphics/core. Private/assets/
model/config/token/vendor/log/backup/version/test/fixture namespaces excluded.
No studio/ local work data. Only reviewed public source, never assume path-name
filter makes an unknown file safe. CLI fixed to local project's repo; require
exact 40-char local commit and explicit path list. No worktree, no fetch, no
git environment override/ambient credential. Git subprocess reads exact blob
mode 100644 only; reject linked/missing/unbounded sources.

Synthetic invocation pattern (replace the placeholder commit and invented source path with explicitly reviewed public source):
    python -B tools/repo_nav/repo_nav.py --commit EXACT_SHA40 --paths graphics/core/example.py --query sample --limit 4
For bounded symbol map omit query and specify --budget 8000. Search uses lexical
name/path/argument tokens; not semantic understanding, call graph, full JavaScript
grammar or source authority. Read actual targeted file context before changing.
Python AST declaration names/args only, JS partial line recognition; complex
signatures marked unknown. The identifiers alone are not confidentiality filtering.
Do not feed private code or unknown unreviewed source. No token quota guarantee.

Outputs are compact navigation aids only. Exact reviewed source stays authoritative; no actual token or quota saving is claimed.

Test:
    cd tools/repo_nav && python -B -m unittest -v test_repo_nav.py

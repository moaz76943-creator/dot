# Claude Code Reels Studio | استوديو مستقل
هذه نسخة مستقلة للابتوب من استوديو Dot؛ الأولوية 70% لدوت، 30% لهذا الاستوديو. يعمل دون Claude Code أيضاً. لا تعدّل Dot أو أي مستودع آخر. لا نشر أو رفع أو حسابات أو مفاتيح أو إنفاق. لا تشغّل مصادر غير مراجعة.

## Quick start (Linux x64 CPU, project root)
- Read README.md and docs/WORKFLOW.md. Run python studio.py doctor. Missing runtime = HOLD.
- Operator supplies verified local runtime: python studio.py --runtime-dir /verified/chromium-cache doctor
- One manual training preview: python studio.py --runtime-dir /verified/chromium-cache demo --job test-001
- Recipe planning: python studio.py plan studio/projects/ID/recipe.json
- After reading actual plan, manually run python studio.py --runtime-dir /verified/chromium-cache preview studio/projects/ID/recipe.json --job ID-hook
- Only after viewing/approving actual hook, explicit operator --full with new job ID renders raw visual sequence. Full audio/captions/QA separate commands in docs/WORKFLOW.md.

## قواعد المالك / Owner rules
English useful cultural facts, Arabic translation with every delivered review; no repeated topics. Strong visible hook within 2 seconds, truthful causal payoff, distinct shots; no static slides, decorative camera-only motion, people, faces, hands, animals, sexual/health-sensitive topics, dangerous/sharp items, astronomy/evolution, flat diagrams/arrows or baked-in image text. No personal branding. Rights verified. No music, male Kokoro am_michael, verified physical CC0 Foley. Final -14±0.5 LUFS, true peak <=-1 dBTP, silence <=.45s. 1080x1920 at 30fps, transparent 94px safe word captions. No fabricated audio/ASR/quality. Tools free and commercially usable; owner lifted earlier tool bans, but new engines need measured value and approved trusted environment. No paid/API fallback. Never release without actual technical and independent creative/rights checks, owner approval, zero Sev-0. Never schedule or publish here.

## Stop/resume
One active renderer on ordinary laptop; one named active job, immutable receipt. Different roles may review distinct inputs, no concurrent writer or chat loop. Reviewer read-only; operator runs local commands only when authorized. Record source/inputs, job ID, last verified artifact SHA, blocker and next exact action. Failed commands retain evidence; no relabel, bypass, automatic retry or remote writes.

Recover existing job explicitly using docs/RESUME.md and same trusted runtime
and QA dependency directory. Never rerender merely to resume; missing or changed
identity and stale lane marker HOLD, no automatic clearing/bypass.

For optional compact code search and an editor-neutral cut map, see the two
small local tools linked in README. Use only exact public source and explicit
query; do not dump full repos, private project data or logs into context.
Keep all authoritative receipts even if compacting chat/context.

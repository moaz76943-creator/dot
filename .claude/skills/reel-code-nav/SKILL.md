---
name: reel-code-nav
description: Find exact local source locations without dumping a repository into the agent context.
disable-model-invocation: true
---
Use manually only. Select explicit reviewed public source files from the allowed
namespaces in tools/repo_nav/README.md and an exact local commit. Run the local
navigator with a focused symbol query and small result limit; read only needed
actual source around matching lines. No private project/asset/log/model/credential
paths, no network, full-repo dumps or arbitrary execution. Map is navigation
only; if lexical search misses, inspect exact reviewed source. Retain original
evidence/receipts. In Claude Code, if available, /context can inspect context
usage and /compact can summarize earlier discussion; neither changes quota or
replaces actual receipts. Plain terminal users can run same utility without Claude.

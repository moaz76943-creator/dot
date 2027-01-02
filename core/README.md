# App Toolkit Core — planning, not execution

A compact reusable Python standard-library advisor for Flutter, native Android/iOS, web and backend projects. Inputs are declarations, not access to any app repository. It does not discover or run commands, install packages, open a browser, call APIs, perform builds, spend money, read credentials, write application code, deploy or authorize release. Tool names are candidates by function, not verified installation, version, current license or availability. Verify source, version, license and actual project compatibility separately. No claim that the GitHub CPU quota or a laptop has sufficient resources.

## Run locally

    python -B advisor.py < example-profile.json
    python -B asset_budget.py < example-assets.json
    python -B -m unittest discover -v

These example profiles and their outputs are entirely synthetic. The CLI reads bounded JSON from stdin and writes JSON to stdout. Unknown fields, duplicate keys, unsupported enum values and malformed profiles fail closed (exit 2). Valid plans exit 0 even if their actual status is HOLD; exit 0 is not approval. Keep profiles in project-specific configuration and never add keys, passwords, tokens, commands, personal data, URLs or application code. Python 3.10+ required; tested on Python 3.12.16, no third-party module.

## Capability profile

`app-planner-v1`: stack and target arrays, change categories, executor (`laptop`, `github_cpu`, `phone`, `unknown`), operating system, architecture, declared capability IDs, evidence states and a release-intent boolean. `parse_profile` makes a frozen dataclass with tuple fields. A different project or environment needs a new profile. IDs are closed enums; the complete accepted values are in `advisor.py`. Mixed projects can declare several stacks, but the exact build route still requires actual source inspection. Unknown backend language deliberately maps to manual project-native runner identification rather than assuming Python or Node.

Recommended workflow: inspect exact source revision and dependency locks, write a new profile with observed environment capabilities, use plan to select relevant tools and missing prerequisites, then separately perform authorized reversible tests on isolated fixtures. Linux cannot establish iOS/Xcode builds; macOS still needs the relevant SDK and a qualified signed release process. GitHub CPU availability, quotas, runtime architecture, runner image and dependency support must be independently checked. Mobile Termux is useful for planning and source checks, not asserted to be a full release-build host. Exact project-native tools/versions, licenses and test scripts need review before invocation. The advisor never runs a tool or invents results.

Base gates: source lock, unit/integration, build, dependency license, secret scan, backup/restore and rollback, documentation. Additional UI/mobile gates cover accessibility, localization and representative device/browser checks; sensitive or data/API changes add security, migrations add fixture checks, performance/release adds repeatable profiling, release intent adds independent release review. Evidence values `unknown`, `not_run`, `pass_reported`, `fail_reported` are only reported status; even all passed reports retain HOLD until actual independent proof and release authorization. Never expose secrets in logs or scan artifacts. Genuine verification includes keyboard/focus/reader/text size/contrast/RTL, placeholder parity, dependency integrity, license review, reproducible builds, failure-path tests, migration restoration and independently reviewable artifacts. Keep backups and rollback points protected; do not assume permission to restore production.

## Per-project asset budget

`asset-budget-v1` accepts an explicit project-specific bundled-byte cap, a closed relative logical asset allowlist, disjoint required offline versus online-required identifiers, and a declaration of asset sizes, SHA-256 and placement (`bundled` or `remote`). The offline-required list must be bundled in this conservative contract; online-required can be bundled or remote. Optional assets must also be allowlisted. It rejects missing required assets, remote-only offline requirements, unexpected assets, collisions/unsafe identifiers and declared budget excess. No universal app size budget is imposed. Online-first versus offline-first choices belong to each app owner.

Manifest SHA and sizes are unverified declarations. The tool never reads assets or opens remote URLs, never changes package configuration, never downloads packs, never measures APK/IPA/web compressed size. The declared byte sum is not the actual packaged/download size. Before adoption independently hash actual files, inspect actual build artifact size and compression, exercise first-install offline mode, verify download integrity/cache eviction/failure/retry and locale/feature-required pack availability in a disposable environment. Explicitly decide which packs must always be bundled and which can load on demand. Preserve current required resources; do not delete or migrate any asset based on this advice alone.

No app is modified by this toolkit, and the example report is not a production result.

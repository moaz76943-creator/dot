# App Development Toolkit — initial independent edition

A standalone design and quality-planning toolkit for ordinary laptops and CPU CI. This is a catalog and original, data-only Python tooling; it is not an application SDK distribution and does not alter an existing application. No packages are installed by the toolkit. No deployment or credentials are included.

- [Arabic guide](core/README_AR.md) and [English guide](core/README.md): project/host capability profile, test planning and per-project asset budget.
- [Initial app tools catalog](catalog/CATALOG.json): 65 unique candidates with roles, public source, dated stars, license metadata, limitations and proposed acceptance tests; actual tool installation/runtime has not been verified. See [Arabic catalog guide](catalog/README-AR.md).
- [Ten priority official-source reviews](catalog/SOURCE-REVIEW.json) ([Arabic report](catalog/SOURCE-REVIEW-AR.md)): eight exact tag root licenses documented, two held; no installed runtime or commercial compatibility claim.
- [Localization audit](localization/README.md) ([Arabic guide](localization/README_AR.md)): bounded JSON/ARB structural consistency, explicitly HOLD unsupported complex ICU and RTL visual review.
- [Dependency inventory audit](dependency/README.md) ([Arabic guide](dependency/README_AR.md)): declared inventory delta and provenance/license/offline evidence, not a resolver or scanner.
- [Accessibility snapshot audit](accessibility/README.md) ([Arabic guide](accessibility/README_AR.md)): declared semantics, touch targets, focus, scale, contrast and RTL review; no actual device certification.
- [Handoff bundle verification](handoff/README.md) ([Arabic](handoff/README_AR.md)): actual deterministic small synthetic ZIP and isolated scratch round-trip; not a production restore.
- [Examples](core/example-profile.json) and [asset example](core/example-assets.json): synthetic inputs.

## Local verification (Python standard library)

From `core/`: `python -B -m unittest discover -v`; `python -B advisor.py < example-profile.json`; `python -B asset_budget.py < example-assets.json`. From `localization/`, run `python -B -m unittest -v test_localization_audit.py` and `python -B localization_audit.py < example-input.json`. From `dependency/`, run `python -B -m unittest -v test_dependency_audit.py` and `python -B dependency_audit.py < example-input.json`. From `accessibility/`, run `python -B -m unittest -v test_accessibility_audit.py` and `python -B accessibility_audit.py < example-input.json`. From `handoff/`, run `python -B -m unittest -v test_handoff_audit.py`. A valid plan is not a passed release. Build, accessibility, localization, device, offline assets, dependencies/rights, security, rollback and release evidence must be verified for the actual project separately. iOS build/distribution needs supported Apple tooling; a phone alone is not a verified release environment.

## Growth

Start from the existing project's stack, choose a candidate by function, test a small synthetic fixture, record exact version/license and resource use, and adopt only after independent comparison. Keep different projects' asset budgets and offline requirements separate. Do not install every catalog item or migrate an application based on popularity. The catalog is a dated discovery list, not a guarantee of commercial rights, ongoing free availability or production compatibility.

## Optional toolkit-only GitHub CPU checks

Use `python3 -I -B ci/check.py` locally for the fixed standard-library suites and manifest integrity check. See [CI scope and branch restriction](ci/README.md). No application build, secrets or release authority; GitHub execution remains unverified.

- [Offline synthetic HTTP response contract](http_contract/README.md) ([Arabic guide](http_contract/README_AR.md)): declared status/content type/body schema and redacted error fixture, no network or real API verification.

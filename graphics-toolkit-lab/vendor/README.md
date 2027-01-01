# Reduced vendor snapshot — graphics lab

Small source-only subset of the already recovered local Dot studio.
No network download, external script execution, installation, runtime
executable, Chromium binary, model weight or private data was added.

| Component | Version | License | Retained |
|---|---|---|---|
| Three.js | 0.184.0 | MIT | ESM module/core, RoundedBoxGeometry, RoomEnvironment, RGBELoader/HDRLoader, GLTFLoader and relative import dependencies |
| Givemotion | 0.1.9 | MIT; bundled fonts OFL-1.1 | Runtime JS/CSS/fonts, CLI code, reusable blocks, original metadata/notices/license |

Evidence: 133 stored scene sources import Three ESM; 101 refer to
RoundedBoxGeometry, 77 to RoomEnvironment, three to RGBELoader and one
to GLTFLoader. The local studio entrypoint runs Givemotion's CLI.
The complete 136-file original Givemotion inventory was verified before
selecting the reduced runtime subset. All retained bytes match the recovered
SOURCE-INDEX.json (source commit d6477d8bdad6a6c815455de5c5697d9ef9a49b5f).

The manifest records upstream identities, versions, original licenses,
relative origin paths, byte counts, SHA-256, and explicit HOLD entries.
Webfonts are non-executable data; original OFL license texts are retained.

## Verify

    python3 verify_vendor.py
    python3 -m unittest -v test_verify_vendor

Missing, altered, extra, duplicate, escaping and symlinked sources are rejected.
The verifier never executes vendored code.
Manifest SHA-256: 8f1cc8bcaf0c2c1c9b010397f4e08d1dc774737f75e0d64e22e8bc7707718ff4.

## Integration and limits

- Three.js direct browser ESM import: sources/three/build/three.module.js.
  Map three to that file and three/addons/ to sources/three/examples/jsm/.
- Givemotion CLI source: sources/givemotion/src/cli.js. This is NOT the
  full distribution: examples, templates, agent instructions, skill packs
  and documentation are intentionally omitted. Do not replace the original
  136-file guarded package with this subset.
- No automatic installs, external CDN downloads or CLI execution. New
  dependencies require source/license review, exact bytes and a sandboxed
  runtime qualification.
- Source-integrity PASS is not a rendering, quality, commercial distribution,
  or upstream authenticity claim. No fresh upstream retrieval was performed.
- Local HyperFrames material is documentation only; the runtime was not
  established here. Other tools are HOLD pending evidence. Do not count this
  as actual tool use in any specific reel.

Retained: 11 Three.js + 79 Givemotion files, 4,239,252 source/data bytes.
Integrity PASS; seven synthetic positive/negative tests PASS.
No render or publication performed.

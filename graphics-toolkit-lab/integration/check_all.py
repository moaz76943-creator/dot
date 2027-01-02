"""Fail-closed local lab check runner; no installs, remote calls or production renders."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
TIMEOUT = 180


@dataclass(frozen=True)
class Check:
    name: str
    cwd: str
    executable: str
    args: tuple[str, ...]
    files: tuple[str, ...]
    integrity: bool = False
    native: bool = False
    isolated: bool = False


CHECKS = (
    Check("vendor-integrity", "vendor", "python", ("verify_vendor.py",),
          ("verify_vendor.py","tools_manifest.json"), integrity=True),
    Check("upstream-integrity", "upstream-audit", "python", ("verify_upstream.py",),
          ("verify_upstream.py","MANIFEST.json"), integrity=True),
    Check("quarantine-next-identity", "upstream-audit/quarantine-next", "python",
          ("verify_quarantine.py",), ("verify_quarantine.py","MANIFEST.json"), integrity=True),
    Check("lottie-quarantine-identity", "upstream-audit/quarantine-effects", "python",
          ("verify_quarantine.py",), ("verify_quarantine.py","MANIFEST.json"), integrity=True),
    Check("filament-quarantine-identity", "upstream-audit/quarantine-pbr", "python",
          ("verify_quarantine.py",), ("verify_quarantine.py","MANIFEST.json",
           "filament/LICENSE","filament/shaders/src/common_defines.glsl",
           "filament/shaders/src/common_math.glsl","filament/shaders/src/common_shading.fs",
           "filament/shaders/src/surface_material.fs","filament/shaders/src/surface_brdf.fs",
           "filament/shaders/src/surface_lighting.fs","filament/shaders/src/surface_shading_model_standard.fs",
           "filament/shaders/src/surface_light_indirect.fs"), integrity=True),
    Check("camera-evidence-pair-digest", "core/camera-visual-lab", "digest",
          ("91892b20883af58e8b9fc497d603cb11a2d39137f614bbc694b495f8742c5b19",
           "6d415a35116cc7e274e002538fb763619b8eb1d53971c5018018d6d192136a40",
           "cdea09f6ea02403a660c231a104005cbb0f313a084ceecb2a98b4bd0159b414f"),
          ("evidence/PAIR-SHA256SUMS","evidence/planned-60.png","evidence/fixed-60.png"), integrity=True),
    Check("material-evidence-pair-digest", "core/material-surface-lab", "digest",
          ("56b81b209b1bee126d76fdb5a0fdea6bf21a941e2a2bf54b458843176e6d3797",
           "18ef75bd1db9e89c5303483616ab2ebdcf5a6a3f69a72c26e4da515d82d797d4"),
          ("evidence/compare-45.png","evidence/measurements.json"), integrity=True),
    Check("material-bc-d-evidence-digest", "core/material-surface-lab", "digest",
          ("fc06a28352f023c4e2ac801c98cd7f307b3e3766a6c093334677c133f7f026c5",
           "7fb1171760d31225d902a75ad45dd4f1a88d1bcbe168a7785a0fc7df1bf64159",
           "531076405e23c6deb1091cf8e6e844fe6e22f91d9c0d2ddcd1c27e563393a1fe",
           "997bf12ce1594fb77fe7bb4c79ead1cf542229bd8e28e4130b59ef4ed03b833e"),
          ("evidence/corrected-B-C-45.png","evidence/corrected-measurements.json",
           "evidence/refined-59.png","evidence/refined-measurements.json"), integrity=True),
    Check("pbr-source-evidence-digest", "core/pbr-studio-lab", "digest",
          ("79172702cb44dbe2a8bd1500a605112a639b2c366fa8f990f3a8f264df3cec38",
           "717a6e1c676a81e1b44274501e4e49f83985cc9dce672fb30d056c03cba12763",
           "8cc15fa00ab7677759771fd8b24a7eb8bdbc99205a40b205608e09d156c165dd",
           "570b6d4a1c704b2636bcde2fc43cbea051780ea1f767e18f1db7c2b7975f640b"),
          ("presets.mjs","presets.test.mjs","evidence/compare-59.png","evidence/measurements.json"), integrity=True),
    Check("rig-motion-evidence-digest", "core/rig-motion-lab", "digest",
          ("1de5a7e13eb311c5a07cd24fa4caaa3db4fea584aac7c980d616d723d7e6ea7d",
           "4f753c79a39943375d279c9ab70b69a85110bd5da10cb121812a39f4293274da"),
          ("evidence/measurements.json","evidence/three-pose-strip.png"), integrity=True),
    Check("rig-detail-evidence-digest", "core/rig-detail-lab", "digest",
          ("5c494c60fa3aa9fb7cd078cf1b9f56faff60e80bcc30fe0c9dabd3c5d5667e48",
           "83bf9650661350eb2638fdaefa34060c7d1718cb435aee1cb9a1165deb683613",
           "dcb25bb3ad1df5926dbc143b424cd45678080ca72a815e7bd5c761ca262f81b7",
           "9eca7a4724b331fbf79ef0d70a936561bfee5da6c651724cbdd2885da2347fe9"),
          ("evidence/projection.json","evidence/sheet-review.jpg",
           "evidence/refined-projection.json","evidence/refined-review.jpg"), integrity=True),
    Check("live-studio-historical-benchmark-digest", "integration/live-studio-adapter", "digest",
          ("a942006e5bbebf06e418a3c37d8bfd3ad4a6d6ca5208426e2dfebaf78841452c",
           "241b340e9f81b09c540f5973229c4ee45b794ccfacb85a3aef697b1a3bbb3509"),
          ("benchmark.json","historical-pilot-identity.json"), integrity=True),
    Check("live-studio-hardened-source-digest", "integration/live-studio-adapter", "digest",
          ("3928518d639f0ee0f15c4b5d66d404896bf7a78c77907137ff66c82154867bad",
           "fa201f3076dffae06ea3e23466e1595eef61bbac0281438d3f5acc8f020eaa29",
           "1aceee1f6ebf204942fc38308c59fd01cc602ad1dbbac56169ff9101d4194a58",
           "a5096b43c8e6beb596414d3768bbd68f8e7cd9a0e903aa4203d7eb6eed3e3901",
           "1b7ea7cbd57873b9cbefe70e9daf081813ab7476a4eac401ecbe752366795b8a",
           "c0b5e5e05e5ce9f50eff61e73342ad992af74644733216b932a8fa9780d004d2",
           "7f4356bfd4661e42883735c4a026ed25dd5c4d9359bad3c4eec0866182982da6"),
          ("pilot.py","test_pilot.py","source_guard.py","trusted-source-manifest.json",
           "derive_trusted_manifest.py","preexecution-verification.json","trust-tests.txt"), integrity=True),
    Check("studio-camera-compact-digest", "integration/studio-camera-pilot", "digest",
          ("82418777596cc7375a54258cc4bf4bbdadb955a7f221fa6bcf95961de9ca9094",
           "03299cccad7ce31f97e5781d86d90a1e20d57ca7ed97e6f779357698d4120032",
           "770c1635756a6fd1103c173a81b61cca88ebff87e7af2203e3fb584d405aa187",
           "ec48ca747f12332025f8a78ae4493bffd7b16f7446d4c8768d749902c11b9a6b",
           "6426fbcfb4a61d4afc87cee45b00ad341184e0b603b6580621f1dfbe0858da35",
           "f37c45f44d91fb9ff03edcdb46a75b631e04987b2aaf6f711e408290f3617297",
           "2b453c419a0bbc1c662f05c0a8eb8957516a70460e176d0e3789fbcd333f205f"),
          ("evidence.json","pilot.mjs","pilot.test.mjs","evidence/SHA256SUMS",
           "evidence/baseline-59-mask.png","evidence/candidate-59-mask.png","evidence/candidate-59.png"), integrity=True),
    Check("studio-camera-source-lock", "integration/studio-camera-pilot", "python",
          ("verify_source_lock.py",), ("verify_source_lock.py","evidence.json"), integrity=True),
    Check("historical-v8-clean-proof-digest", "integration/release-clean-proof", "digest",
          ("607c066c770961592b83c9d5408fe38452a4b60415799c9bb306f68b06afe69a",),
          ("3958061-proof.json",), integrity=True),
    Check("historical-v9-clean-proof-digest", "integration/release-clean-proof", "digest",
          ("fde32816c7cd1670f215d7e403d6fe5eca0e02abeb290649d8b1e60307ebdd83",),
          ("b7c31a2-proof.json",), integrity=True),
    Check("title-contrast-evidence-digest", "integration/title-contrast-lab", "digest",
          ("06041df795de995e21f14d3504929f024b6229e0bdbb61bb35b00fcefbc84b72",
           "2803c9467341014623166b60fae783b2e89a0c2d48d4fd65caf2c12280d889d0",
           "7ec9419b353e9f7a1d6956cb487c28c3f7e20c9122094232187188f07a35b540",
           "05031caaa8521450012bb9f3a0e7152b17b3fd66aa753c9acfd51284af38e0b8",
           "4195a5dada2ec9c56472638c834ad9664326429811345dcb9368eebce015e8c5"),
          ("title_contrast.py","test_title_contrast.py","evidence/c011-adjacent-proxy.json",
           "evidence/representative-results.json","evidence/test-results.txt"), integrity=True),
    Check("traffic-plan-evidence-digest", "integration/traffic-candidate", "digest",
          ("bfa8d219e25acc14f880c4e4ce664239eb7e80519df77ea1a9f37d32c7e0a1c4",
           "c789931a59a8cb593334705a995155ea95a6a46429ef73905479bdd7a73853ea",
           "468d217724d355651c486402243ac53682bf006dd16ebad76e897e4a596b9801",
           "6cde9ab3e655abf6700247ad3723446b08beb9d798732688322caa10621874c4",
           "6fe43dfc54ccc7135fed279c44860b0f331ac5ee1b030b69b874414224e2ca08",
           "80dfe10d22ca5db2c01ca9d58bfa4fe29d0d273150a85baedfceb3ce1e163cdc",
           "2bdde001f6a979eef40c2e7964eaa46e6f5d9c6af72f7fbaf8da2d35e466d284"),
          ("scene-state.mjs","scene-state.test.mjs","fixture-evidence.json","narration-plan.json",
           "storyboard-structure.json","structure-proof.json","test-results.txt"), integrity=True),
    Check("historical-v10-clean-proof-digest", "integration/release-clean-proof", "digest",
          ("7d7d92192f92880963605965af33fbf66c4451983138727f90c24b9dd0cc6314",),
          ("f5b43d2-proof.json",), integrity=True),
    Check("live-studio-hardened-reference-replay-digest", "integration/live-studio-adapter", "digest",
          ("c30535804368be484804437dd1600116b8bffe069d8151d2242c8596cdb5054e",),
          ("hardened-reference-replay.json",), integrity=True),
    Check("road-environment-source-evidence-digest", "core/road-environment-lab", "digest",
          ("ca4a275eed6f56c2e00830cf16c8b3c8c74426de452cb434d50e417b21c3c06b",
           "9025f0fb5e6633f964c969f55d443feed2b597b4e6b5741af4e40de696b5f495",
           "257336163202a51967bdf1138e6d96196565048eba370fa621559fcc5c5875fd",
           "ee38f1734cb96b8b25b0080acefa9d0ee204f771b34dd8ee756ead379173206f",
           "adcd209a1d27831bbe012a11c5523f5a0020cb2211ab47b71b968d471cf33647",
           "c12344d27ebea6b0e24f6f3642562911f58322cf6b5c34b89166997da2f5d649",
           "986a5d3312979c61d0131c4fc0de762ca88fc70019cca61f6c91a3275e079018",
           "336a7149cfc02981f5bbd217f07010acece5a44ff01d9328c40e397bd25d8621",
           "979571da19f2884b784b8eb031765d7b6a5713136e85461ba82d95d2465f95f5",
           "34114c6337c5e0869db6882cb0c09177f0ba3d5e68297203d2b48f4dbae091d6",),
          ("road.mjs", "road.test.mjs", "neutral-road.mjs", "neutral-road.test.mjs", "evidence/measurements.json", "evidence/neutral-measurements.json", "evidence/neutral-pins.json", "evidence/neutral-review.jpg", "evidence/review-45.jpg", "evidence/source-pins.json",), integrity=True),
    Check("vehicle-asset-source-evidence-digest", "integration/vehicle-asset-lab", "digest",
          ("42b9d1f58647372ed8dffd8e000ae56726f4e9573cd115f2140f11bc39deb9fc",
           "0988d11ef15a4f5ee2b456e25ba5273ea3c623fe80c9e53dd582c939cd4f09af",
           "239e2284ebd4fb7221950eca76c6c7ebf7f3f93246460510e48a7ba8e6e48ced",
           "0202054714a4451d9bf4b18b2de3c428a729ea74759b45357bc81979e8bb084f",
           "8eddb15c27efdbf6ca3428aee771c876eb546dbf878e2f69cd57ddf8ed9c3c0b",
           "b605aed6733bede108fecfd045daf1e36d72fab9ed334cb6eaa1bd1345483b90",
           "d27ad3fe5265693458222f1e1f9602bd4ff1e20e47afc43ce0e20ca851a5d496",
           "f8a4d65dc92d170609870bc8c8d0c10f150b1e914a816efade422e94f46c5cec",
           "599e180ddd830d55d0cf4755b1a6de85ee5471f98dbe3c1083365e6c23d93410",
           "3d79565eabff66c44b338aaec391d51d04bd6aaff72b079e9bcbb0479ed1d31e",
           "f62f2afeb2693724059a63ba07401a34d761401a01253c656e4c26b90503154d",
           "83f27c7437aa809f196171a04d50672a71e3d8ce358767d7b89d263c9d497654",),
          ("inspect_data.py", "inspect_tevy_metadata.py", "test_vehicle_data.py", "clean_jujuba.py", "clean_spectral.py", "repair_winding.py", "data-evidence.json", "derivative-evidence.json", "jujuba-clean-evidence.json", "tevy-metadata-evidence.json", "winding-evidence.json", "test-results.txt",), integrity=True),
    Check("handoff-source-evidence-digest", "integration/agent-handoff-lab", "digest",
          ("b6bfc8ab402bd7a014b99a853605a04c286e66ddc91c92e2be8742bde44b17b1",
           "9bc0a763b0a138b9d5cff68eea04bed4362509baec9c57265f11bdf9289eddb6",
           "61307d772dc60b4a1e77211732b7a848eea29c3c4b5f487c7ef494756aa07a25",),
          ("handoff.py", "test_handoff.py", "test-results.txt",), integrity=True),
    Check("foil-source-evidence-digest", "core/foil-hero-lab", "digest",
          ("dec32d2ed5ef51aee6f2f5299297621476e645b2927fdfcc01a74da18b5754c9",
           "b668d74ede48d77084949496a184a3493cd02fcbebab5d026a83a0618b21fbc1",
           "a85286c41a0460795e5d2deafb44410466799ddb13f27ecede6b48b2424693e8",
           "f25a90b9795463445ed0436c3ac015d33a7c0846e0444b69efe317ef9fda968c",
           "55f562567fd67fad8fc7c94fe5691e3c3e6c03a3f9acf1c5b57754e381e25e10",
           "8cca80bbb3704c6524422c7a9f9f3ee83e2d72923f410a5050b796616aed2f3c",
           "4d36b20bcbdba67e0770121c7d361eb1938df93c70754f15efea88d86e4eb7ac",
           "1bb13a498c7895ef74323c67bf7e2c34b7f58d21ed83f60dd95a79bb943ae1ca",),
          ("foil.mjs", "foil.test.mjs", "corrected.mjs", "corrected.test.mjs", "evidence/measurements.json", "evidence/review-45.jpg", "evidence/corrected-measurements.json", "evidence/corrected-review.jpg",), integrity=True),
    Check("historical-v13-clean-proof-digest", "integration/release-clean-proof", "digest",
          ("7343edc89c856d2b648cf7f37dfef45b21e58c3099fdbb51daf79c79f3e7b6d6",),
          ("0e752cf-proof.json",), integrity=True),
    Check("manager-replay-historical-source-evidence-digest", "integration/manager-replay-lab", "digest",
          ("c87f143ce103a554e27625021bb0dec96e1c7f91d51d3bc0a50bf5bb4598e644",
           "7f0b6c1bec6e8bfa195cc0ace9767ec3ba579ef667aaf525a9e398ee7d4f8678",
           "2e2e350e044a13d694e090837845281beebecf15b028aeb9f1c876a1cd3c801e",
           "2db35292f206923c3897d1c472c8dde2acebc3c0e4557a447738f1c46b2af707",
           "9799fd4307bd0ce85e7a18f89cb7d5436a33cd53e6c9b5dab704131ada408be4",),
          ("replay.py", "test_replay.py", "test_replay_boundary.py", "replay-evidence.json", "test-results.txt",), integrity=True),
    Check("foil-feed-source-evidence-digest", "core/foil-feed-lab", "digest",
          ("c33395e2b507791d0b9e50840daa65dbe4d245e522bd3774f0f21223e20c3d3a",
           "29245afee54fe77fb10028f03cd3bc8b67c10386a50a71e5790e82efcb7fdf1c",
           "9ac3d2a2a6fb32bc5b907ef2cafe45b9535a6edfd97dec925e41e7354c288677",
           "92bc0b863412467344b9b61065bff125308e606d6544e350ba9c2c6bc9b61cfd",
           "e516cf3b16ce1ff63a5db19b175fd931ddafc9a0d9146d4841c80856d04e1b5f",
           "d7dd14f0d04554c92bf64841682faa046df274eb94f93a03c9365b5c2cb4a7a6",
           "957a4b0e30a213f1e8c645e39f0f4e2f4e81d4ddd3cfdc3588997f53aafe64f9",),
          ("feed.mjs", "feed.test.mjs", "bench-stills.mjs", "evidence/decoded-five-frames.jpg", "evidence/end-stills.jpg", "evidence/preview-receipt.json", "evidence/still-measurements.json",), integrity=True),
    Check("foil-stage-source-evidence-digest", "core/foil-feed-stage-lab", "digest",
          ("6d4c7db5d1e120483591709f6afc5128174fe186300cea6de155c814c98cf95d",
           "27c049eb649c5d7f0f18a38ce35a53f0a7f16106c03c46d601ab0bf5008897d0",
           "a566a809032abf318465010361e4963223217dd4e40c8683a050093654f6cb39",
           "d1f16b06016f8497e4d124d6fc329569148707e2f2d054918b972aac788db125",
           "ca466c7e20af2d042b76388585ab1a4cae42f2bc17acd17c2bb03d304080e255",),
          ("stage.mjs", "stage.test.mjs", "bench-stage.mjs", "evidence/D-E-frame54.jpg", "evidence/still-measurements.json",), integrity=True),
    Check("historical-v15-clean-proof-digest", "integration/release-clean-proof", "digest",
          ("c90c13d1141f7b316b6e6e0d2aa8d2c9c936683b2adfc91c774dd4cd03d7c044",),
          ("54b03e0-proof.json",), integrity=True),
    Check("admission-source-evidence-digest", "integration/admission-lab", "digest",
          ("b746c90c1bc1cdeea938433923ffbea14adbea84f4d19f939fadb9aeb121cd46",
           "8df05a7fbfaadeb0ab0a782e8a4600a155690272440ee3c383153386af3163d5",
           "623000442883ef052033a8cdf273b08aaab811c589912890f82c3448430d47dd",
           "df8be6dfe764294997c6fdb7fff99c759221ed6f7c58225fd6cc307777da2fa5",
           "1da9efcdf6df7e5c6f672f32a0abae4b7109da9636bf7622f6d0c8b0d1c378b7",
           "8b92cbd8fa9c23ef52993f275b941ed4bc39fabee1b895bdcfb528b975a1ac1f",),
          ("admission.py", "test_admission.py", "benchmark.py", "benchmark.json", "README.md", "test-results.txt",), integrity=True),
    Check("foil-spool-source-evidence-digest", "core/foil-spool-lab", "digest",
          ("7be227e407ac7ffb12e7b584bca59f2d3de958e48a1df4661633d4eba5fa65a7",
           "9b782a503f28f7deef1814f1a439f8fb52c58d3ab89cf7e38446dbc3f7eec083",
           "cdc5439a32435d5d5619d1f948978efd1d77dd3f1157b2d0b2a38f25584d41e0",
           "b8ec470e5e2aa00532e18651b0563b7bd2630c9ad2b9713a1c5531b912293938",
           "fa0dad95c63434b911425e335a3251f1fa6a135a96d3b64cfb5f1d0280ff99ef",
           "91165c223712b273c17b98aeacf138ed7fa874a54d35a19683f716e108711f0a",
           "18cc595a9639aab9ac9a29f06e653bba4e92b0ea532ea1b1c8f62b88ab54ab11",),
          ("spool.mjs", "spool.test.mjs", "bench-spool.mjs", "README.md", "evidence/reference-pins.json", "evidence/still-measurements.json", "evidence/v2-spool-frame15.jpg",), integrity=True),
    Check("historical-v16-clean-proof-digest", "integration/release-clean-proof", "digest",
          ("f16f8e94ff5439d7242c489fe0db6cfa5a2dc96513f6f2707cb0b6bc1611d72e",),
          ("0a0e924-proof.json",), integrity=True),
    Check("atomic-admission-source-evidence-digest", "integration/admission-atomic-lab", "digest",
          ("6a53806569d9e8358840d1fa764727e1bc2412a9133a62f9100fc8ab97dc94f1",
           "bd774af3492fa910b6fa85d3a2823d7afbf5cecf3d30ddc8c7b8198653b001c3",
           "9df17d2028773c01115365cf4a3ca37660bca24c3968bba1fa9ff37bbee73436",
           "a1bd10b2f49aeefdeb71679fc459419be110d89c759f2776d61c33970077dad1",
           "9586abe599180af6a2debdc0113a053ac9b890a36eb7a00006bfb4e8fdce7a81",
           "d253966f8d965f8e1544cee66e48c2a1d03b6697ccc6e8784d852c5661256b35",),
          ("atomic_fixture.py", "test_atomic_fixture.py", "fixture_proof.py", "README.md", "evidence.json", "test-results.txt",), integrity=True),
    Check("glyph-capture-source-evidence-digest", "integration/glyph-capture-lab", "digest",
          ("a711fbfdff860f40e8befe5c78980b94fb88fd63ee132e051927885d34bdb919",
           "f78372ffd96dba6d39a793e47b30ef21cc8655e239ac37f48584a144444c4efe",
           "7d9bfaec96ce12467f2a5e9a18d3a3522a81920847d599818645fde4ec55853a",
           "0166f74dcccd01f0d8dd8d6e667bb44665e6ac5421e4ef5cdc019de875eb791e",
           "ac0a5c5e7a68a072788601c7bb73bb4639bdabb5e474b4d339e7c010df3df060",
           "328c92167a4b0e0bcfd77dc3b09ea54b854e8a9a6366034ffa2f4e53b90be6f6",
           "61dad8be6c71b90c86c75db6e160bbb1ab61f05be39eb307a57f598f4430e08f",
           "b6f02f613e09b0f4befbe14c189ee5bf8a956a59e293550324ebe4fad2dac1e9",
           "caa47a8a860d08428e42023eb3520f06091281e02ca06d3593740ad1b4ae459b",),
          ("README.md", "SHA256SUMS", "audit_capture.py", "capture_fixture.py", "test_glyph_capture.py", "corrected.ass", "negative.ass", "evidence.json", "test-results.txt",), integrity=True),
    Check("subject-motion-source-evidence-digest", "integration/subject-motion-lab", "digest",
          ("42f575b40ddf032bb07b4000ad9461c953308f794fe0bf6983b539c3539f8139",
           "1528398a6c3bc4f16add40956c9f48b6c10fd27c97b6e5a9744696662dac6128",
           "aace7fe2dd879e8ae0f591ca0ecf65c9dad8611d50a09112176f813482b9555d",
           "3235330d140abb4551827914917b2e54b3a83510a69c1d3d539d2c8ead34c2a5",
           "7a126259e5c21e0126d5d9227a7c0a226049eb8b8e6a4a272ce95cdc32a9ecbc",
           "32d5cacf6b43740e494e681bf280e725d0fe281c1e1fa0e9b3d2f2972a8ce5fc",
           "a40e0df10b0668569d0da84f54a3e2089947c4a72ec6b6a99c8b110df80828e6",
           "e380ab0b437d8b3c687ae2f2627c240b67aac1f883ad99826f73c2b47183c623",),
          ("subject_motion.py", "test_subject_motion.py", "actual-plan.json", "actual-receipt.json", "tests.log", "actual-test.log", "README.md", "SHA256SUMS",), integrity=True),
    Check("historical-v17-clean-proof-digest", "integration/release-clean-proof", "digest",
          ("3248f2431adb9e9ce38dbf5d4c5b473f3821e80ee3133188f92339e18d26b1b8",),
          ("bf702a6-proof.json",), integrity=True),
    Check("window-source-evidence-digest", "core/window-lab", "digest",
          ("263cc45e9045cb63a77bff488dc6b65ffe371cae0835902d2a8c5b5c942feccd",
           "3a5741813f26f9b86cd1a675c40f6f69d281a5e44f786ad099dcfe4475b3cfa5",
           "fd83bd6aa66e6f708755b7b7c42fbbd82ba25f03d2b3890738c4043aab8431d6",
           "61b9268101304d587084ff9cc10c873315d91acf1746bb4c7cf9996c73bbd78f",
           "90b0384fa8151c3c6870716d45e33c965a6f4f4457ac7ae179c64446c5ac54a2",
           "7a79699f448c3a3a5b6ab056fbc47e871555d40cbe6c21cbb94e49e1e3378a76",
           "927f056a48ddc9ad0c032bb7e7f060c508f00d9a92110ac54a0fa409b77e32d1",),
          ("window.mjs", "window.test.mjs", "bench-stills.mjs", "README.md", "SHA256SUMS", "evidence/still-measurements.json", "evidence/surface-cavity-frame30.jpg",), integrity=True),
    Check("window-wipe-source-evidence-digest", "core/window-wipe-lab", "digest",
          ("748032346016348b996535187bd942bdefdf28b7dcee9bfea1fb05fa304a1db0",
           "e805a03633d07eb358f776c3813ba749dd3765eb5f600136a7e23b9a38fac39e",
           "2b761fcb6f7d0d9d39024ea4c365e171e6252a5462b418057230ef5154f13b8c",
           "3b08ef0c3834737b63cca914062323728eedfa8bbdac9fde71d1547bc3037e8d",
           "ca9a0267d21c32cd0343f4517c75fdad1b4dbddb513073252047a44a0b434f9a",
           "0903e2d5ffbba9b559b7a4458acf2998100c03f9f2185b88d04762aab97f384d",
           "a3585832b8300809fd14388f41e63af8631077bfb1328328eb7dd3b51b83f99d",),
          ("wipe.mjs", "wipe.test.mjs", "bench-compare.mjs", "README.md", "SHA256SUMS", "evidence/before-after-composite.jpg", "evidence/still-measurements.json",), integrity=True),
    Check("host-resource-source-evidence-digest", "integration/host-resource-lab", "digest",
          ("85a94b75e34b7bbeb061c3d1d179072589f71c84f557995790f80edee5554ad7",
           "071c226902fddfb4448eb63632cf2324d22a765a02f2153f6a32ac7bc32361d5",
           "3537ace66cb8bf3db2ef5f485040d816092d3728506cf350b4ab794921f61a14",
           "2cd2dca7802590f0e472fedb39adb43f493b7ef23d3cd54ac59b4a8cc4fa65c9",
           "f71553da9b8d89cf801184d5563a1b6e505d4ee40f209fa048965506472cd506",
           "1fd0912d0403c9a0004dca6961af7b0c0d8faff6d11e611caa69c17806ef3f5d",),
          ("README.md", "evaluate_host.py", "evidence.json", "host_sample.py", "test-results.txt", "test_host_sample.py",), integrity=True),
    Check("photo-motion-historical-evidence-digest", "integration/photo-motion-proof", "digest",
          ("d24ceedc46b7683b354b3d83d37b74d7208d7d84876988ca38a96e4a7e1f16be",
           "8cf5c7eda4dba1d6e212e9769d641a9576f6af19825fab226597078d6425f793"),
          ("README.md","evidence.json"), integrity=True),
    Check("historical-v18-clean-proof-digest", "integration/release-clean-proof", "digest",
          ("8c1a5319787327484c8ff35a4bb31b0444acaa8f4903398e7bcd27e5a32be6ac",),
          ("0969829-proof.json",), integrity=True),
    Check("audio-reuse-source-evidence-digest", "performance/audio-reuse-lab", "digest",
          ("6eca483cc19cbc6c83f3f5cbafb01e7e6523b7344be2654b76083c0a9e0d6300",
           "1e074a71d42bb16d0212f85f5aaaefb70b4de493d1484c02f87026bf467c5c4f",
           "5844e51d1242a58c9267b11a27e800453412a20db4d05f4edd73d4ed8bdc1a11",
           "fa42cbce226cc83b846799e2401189f62294d470e16a6439f60dc9a788d55d1b",
           "8c25d58550edf7af00005a9bf57fc344caf878ea656c51e00a291e17f3c1c464",),
          ("README.md", "audio_reuse.py", "evidence.json", "test-results.txt", "test_audio_reuse.py",), integrity=True),
    Check("partial-repair-historical-proof-digest", "integration/partial-repair-proof", "digest",
          ("e222e403a802cefbe469a0fa8e375c5487ee16038941076cb95911ea19614dba",
           "e89668795e4bc165d87dd565a94802427e8c76a7694b34c6b2966755c9ee07d2",
           "76a192691185b42ae2027e0719ff7558511615f4c10643a8e5299c38c4cd7974",
           "eac45fceaab88fa992a24cf258de6266a01860ec3b960db52abc9c8d3f52bdfb",),
          ("README.md", "historical-review.md", "raw-split-feasibility.json", "final-split-feasibility.json",), integrity=True),
    Check("vendor-negative", "vendor", "python", ("-m","unittest","-v","test_verify_vendor"),
          ("verify_vendor.py","test_verify_vendor.py","tools_manifest.json")),
    Check("upstream-negative", "upstream-audit", "python", ("-m","unittest","-v","test_verify_upstream"),
          ("verify_upstream.py","test_verify_upstream.py","MANIFEST.json")),
    Check("quarantine-next-negative", "upstream-audit/quarantine-next", "python",
          ("-m","unittest","-v","test_verify_quarantine"), ("verify_quarantine.py","test_verify_quarantine.py","MANIFEST.json")),
    Check("lottie-quarantine-negative", "upstream-audit/quarantine-effects", "python",
          ("-m","unittest","-v","test_verify_quarantine"), ("verify_quarantine.py","test_verify_quarantine.py","MANIFEST.json")),
    Check("filament-quarantine-negative", "upstream-audit/quarantine-pbr", "python",
          ("-m","unittest","-v","test_verify_quarantine"),
          ("verify_quarantine.py","test_verify_quarantine.py","MANIFEST.json")),
    Check("core-timing", "core", "node", ("--test","tests/timing.test.mjs"),
          ("tests/timing.test.mjs","src/timing.mjs","src/studio.mjs")),
    Check("liquid-state", "core/effects-lab", "node", ("--test","state.test.mjs"),
          ("state.test.mjs","state.mjs","liquid.mjs")),
    Check("path-math", "core/path-lab", "node", ("--test","path.test.mjs"),
          ("path.test.mjs","path.mjs")),
    Check("path-visual", "core/path-visual-lab", "node", ("--test","flow.test.mjs"),
          ("flow.test.mjs","flow-state.mjs","flow-visual.mjs")),
    Check("camera-math", "core/camera-lab", "node", ("--test","camera.test.mjs"),
          ("camera.test.mjs","camera.mjs")),
    Check("camera-review", "core/camera-lab", "node", ("--test","review.test.mjs"),
          ("review.test.mjs","camera.mjs")),
    Check("glass-material", "core/glass-realism-lab", "node", ("--test","glass.test.mjs"),
          ("glass.test.mjs","glass.mjs")),
    Check("glass-refined", "core/glass-realism-lab", "node", ("--test","refined-glass.test.mjs"),
          ("refined-glass.test.mjs","refined-glass.mjs","glass.mjs")),
    Check("material-surface", "core/material-surface-lab", "node",
          ("--test","surface.test.mjs","corrected-surface.test.mjs"),
          ("surface.test.mjs","corrected-surface.test.mjs","surface.mjs","products.mjs","corrected-surface.mjs")),
    Check("material-framing", "core/material-surface-lab", "node",
          ("--test","framing.test.mjs"),
          ("framing.test.mjs","framing.mjs","products.mjs","refined-surface.mjs")),
    Check("composition-math", "core/composition-lab", "node", ("--test","composition.test.mjs"),
          ("composition.test.mjs","composition.mjs")),
    Check("pbr-presets", "core/pbr-studio-lab", "node", ("--test","presets.test.mjs"),
          ("presets.test.mjs","presets.mjs")),
    Check("rig-motion", "core/rig-motion-lab", "node", ("--test","rig.test.mjs"),
          ("rig.test.mjs","kinematics.mjs","rig.mjs","camera.mjs")),
    Check("rig-detail", "core/rig-detail-lab", "node", ("--test","detail.test.mjs"),
          ("detail.test.mjs","detail.mjs")),
    Check("rig-refined-detail", "core/rig-detail-lab", "node", ("--test","refined-detail.test.mjs"),
          ("refined-detail.test.mjs","refined-detail.mjs","detail.mjs")),
    Check("performance-fixture", "performance", "python", ("-m","unittest","-v","test_performance"),
          ("test_performance.py","shot_cache.py","raw_pipe.py"), isolated=True),
    Check("mesh-preflight", "performance/mesh-preflight", "python",
          ("-m","unittest","-v","test_mesh_preflight"),
          ("mesh_preflight.py","test_mesh_preflight.py"), isolated=True),
    Check("scene-plan", "integration/scene-planner", "python",
          ("-m","unittest","-v","test_scene_planner"),
          ("scene_planner.py","test_scene_planner.py"), isolated=True),
    Check("work-budget", "integration/work-budget-lab", "python",
          ("-m","unittest","-v","test_work_budget"),
          ("work_budget.py","test_work_budget.py"), isolated=True),
    Check("receipt-planning", "integration/receipt-planning-lab", "python",
          ("-m","unittest","-v","test_receipt_adapter"),
          ("receipt_adapter.py","test_receipt_adapter.py"), isolated=True),
    Check("storyboard-structure", "integration/storyboard-lab", "python",
          ("-m","unittest","-v","test_storyboard"), ("storyboard.py","test_storyboard.py"), isolated=True),
    Check("hybrid-budget-dry-run-only", "integration/hybrid-inference-lab", "python",
          ("-m","unittest","-v","test_hybrid_budget"),
          ("hybrid_budget.py","test_hybrid_budget.py"), isolated=True),
    Check("live-studio-boundary", "integration/live-studio-adapter", "python",
          ("-m","unittest","-v","test_pilot"), ("pilot.py","test_pilot.py","source_guard.py","trusted-source-manifest.json"), isolated=True),
    Check("tool-selection", "integration/tool-selection-lab", "python",
          ("-m","unittest","-v","test_tool_selector"), ("tool_selector.py","test_tool_selector.py"), isolated=True),
    Check("studio-camera-unit", "integration/studio-camera-pilot", "node",
          ("--test","pilot.test.mjs"), ("pilot.test.mjs","evidence.json")),
    Check("title-contrast", "integration/title-contrast-lab", "python",
          ("-m","unittest","-v","test_title_contrast"), ("title_contrast.py","test_title_contrast.py"), isolated=True),
    Check("traffic-plan", "integration/traffic-candidate", "node",
          ("--test","scene-state.test.mjs"), ("scene-state.test.mjs","scene-state.mjs"), isolated=True),
    Check("road-environment", "core/road-environment-lab", "node",
          ("--test","road.test.mjs"), ("road.test.mjs","road.mjs")),
    Check("road-neutral", "core/road-environment-lab", "node",
          ("--test","neutral-road.test.mjs"), ("neutral-road.test.mjs","neutral-road.mjs","road.mjs")),
    Check("vehicle-data-synthetic", "integration/vehicle-asset-lab", "python",
          ("-m","unittest","-v","test_vehicle_data"),
          ("inspect_data.py","inspect_tevy_metadata.py","test_vehicle_data.py"), isolated=True),
    Check("handoff-synthetic", "integration/agent-handoff-lab", "python",
          ("-m","unittest","-v","test_handoff"), ("handoff.py","test_handoff.py"), isolated=True),
    Check("foil-math", "core/foil-hero-lab", "node", ("--test","foil.test.mjs"), ("foil.mjs","foil.test.mjs")),
    Check("foil-corrected-projection", "core/foil-hero-lab", "node", ("--test","corrected.test.mjs"),
          ("foil.mjs","corrected.mjs","corrected.test.mjs")),
    Check("manager-replay-portable-boundary", "integration/manager-replay-lab", "python",
          ("-m","unittest","-v","test_replay_boundary"), ("replay.py","test_replay_boundary.py"), isolated=True),
    Check("foil-feed-motion-math", "core/foil-feed-lab", "node", ("--test","feed.test.mjs"), ("feed.mjs","feed.test.mjs")),
    Check("foil-stage-projection", "core/foil-feed-stage-lab", "node", ("--test","stage.test.mjs"), ("stage.mjs","stage.test.mjs")),
    Check("admission-dry-run", "integration/admission-lab", "python",
          ("-m","unittest","-v","test_admission"), ("admission.py","test_admission.py"), isolated=True),
    Check("foil-spool-math", "core/foil-spool-lab", "node", ("--test","spool.test.mjs"), ("spool.mjs","spool.test.mjs")),
    Check("atomic-admission-private-fixture", "integration/admission-atomic-lab", "python",
          ("-m","unittest","-v","test_atomic_fixture"), ("atomic_fixture.py","test_atomic_fixture.py"), isolated=True),
    Check("glyph-capture-boundary", "integration/glyph-capture-lab", "python",
          ("-m","unittest","-v","test_glyph_capture"), ("audit_capture.py","test_glyph_capture.py"), isolated=True),
    Check("subject-motion-synthetic", "integration/subject-motion-lab", "python",
          ("-m","unittest","-v","test_subject_motion"), ("subject_motion.py","test_subject_motion.py"), isolated=True),
    Check("window-depth-math", "core/window-lab", "node", ("--test","window.test.mjs"), ("window.mjs","window.test.mjs")),
    Check("window-wipe-math", "core/window-wipe-lab", "node", ("--test","wipe.test.mjs"), ("wipe.mjs","wipe.test.mjs")),
    Check("host-resource-synthetic", "integration/host-resource-lab", "python",
          ("-m","unittest","-v","test_host_sample"), ("host_sample.py","test_host_sample.py"), isolated=True),
    Check("audio-reuse-synthetic", "performance/audio-reuse-lab", "python",
          ("-m","unittest","-v","test_audio_reuse"), ("audio_reuse.py","test_audio_reuse.py"), isolated=True),
    Check("hook-visual-event-coverage", "integration/hook-motion-gate", "python",
          ("-m","unittest","-v","test_gate"), ("gate.py","test_gate.py","historical-negative.json"), isolated=True),
    Check("photo-deform-math", "core/photo-deform-lab", "node",
          ("--test","deform.test.mjs"), ("deform.mjs","deform.test.mjs")),
    Check("historical-v21-clean-gate-digest", "integration/release-clean-proof", "digest",
          ("98ac2fe913445d1ce9515a2b1ade21b89992ddb4ed0ce49c327761aafc11b25b",
           "ac6453c9c45a8427db4fffea864caae0066c0c22bff204542ed9e15d6dc2fc44"),
          ("22cf12b-proof.json","288f267-proof.json"), integrity=True),
    Check("state-continuity-synthetic", "integration/state-continuity-lab", "node",
          ("--test","state-continuity.test.mjs"),
          ("state-continuity.mjs","state-continuity.test.mjs","PUBLIC-FILES.json","README.md",".gitignore"), isolated=True),
    Check("caption-edge-contrast-synthetic", "integration/caption-edge-contrast-lab", "python",
          ("-m","unittest","-v","test_edge_contrast"),
          ("edge_contrast.py","test_edge_contrast.py","README.md","LICENSE","SHA256SUMS"), isolated=True),
    Check("historical-v22-clean-proof-digest", "integration/release-clean-proof", "digest",
          ("b6fef972b95fccd0f6cd09b377bc364d48c8c2df8420ceed61798f3f542159b3",),
          ("91ae8cd-proof.json",), integrity=True),
    Check("uplika-review-digest", "integration/uplika-tools-20270102", "digest",
          ("24a3d0804aec0ba7b72076679ab8ed921f6edf32ddaf3a90a4bcfad8bd6dc449",),
          ("REVIEW-AR.md",), integrity=True),
    Check("gsap-inert-reference-digest", "upstream-audit/references/gsap-skills", "digest",
          ("51b04b06556662dd817e8f4aa6d06bc7139dc73739e1319a7233cfde3e147b90",
           "a47647e4b032c8745ea78f4f39c96929da318d70c94a3a7629dac6bb349cc5c6",
           "a99c99877d0dfec5ca2ac504daed33a83c2a09fa4ead53a2e905c92f8bdfeafe",
           "3887b47e050ab5afbe2a9a820f23d39fa02ab785e06a343be44c6f91d84d12b3",
           "cb5408d6fba707aabcbfe3320317a14c1f8fca6070074e5261047930f50d441e",
           "1a8b0f39cc4be3ed3d834b89672e4ae2f151b901dc3450bebf10bbc45379fe02",
           "1927bcc4ea95b38203404ad5ea1d060b15c4a886c65ae53e885ff1793aabe0ba"),
          ("LICENSE","MANIFEST.json","README.md","gsap-core.reference.md","gsap-performance.reference.md",
           "gsap-timeline.reference.md","gsap-utils.reference.md"), integrity=True),
    Check("timeline-placement-synthetic", "integration/timeline-placement-lab", "node",
          ("--test","placement.test.mjs"), ("placement.mjs","placement.test.mjs","README.md","test-results.txt")),
    Check("hyperframes-bridge-synthetic", "integration/hyperframes-bridge-lab", "python",
          ("-m","unittest","-v","test_bridge"), ("bridge.py","test_bridge.py","README.md","PUBLIC-FILES.json",
          "fixture/scene-plan.json","fixture/caption-events.json","fixture/timing-contract.json","fixture/index.html","fixture-receipt.json"), isolated=True),
    Check("editorial-shot-recipe-synthetic", "integration/editorial-shot-recipe-lab", "python",
          ("-m","unittest","-v","test_recipe"), ("recipe.py","test_recipe.py","README.md","IMPECCABLE-REVIEW.md"), isolated=True),
    Check("fixed-physics-synthetic", "core/fixed-physics-lab", "node",
          ("--test","physics.test.mjs"), ("physics.mjs","physics.test.mjs","README.md","LICENSE","measure.mjs",
          "measurement-1.json","measurement-2.json","measurement-hardened-1.json","measurement-hardened-2.json","measurement-final.json","SHA256SUMS")),
    Check("particle-cue-synthetic", "integration/particle-cue-lab", "node",
          ("--test","particle.test.mjs"), ("particle.mjs","particle.test.mjs","README.md","test-results.txt")),
    Check("capture-readiness-synthetic", "integration/capture-readiness-lab", "node",
          ("--test","test-capture-readiness.mjs"), ("capture-readiness.mjs","test-capture-readiness.mjs","README.md","PUBLIC-FILES.json","NATIVE-PROOF.json")),
    Check("capture-readiness-evidence", "integration/capture-readiness-lab", "digest",
          ("b283339a8faceae6e3cae1a4b437f7139665a21d9767e9465af06cbda517e277", "90b62e0d47da706dbdcc8cb117f010c59a941daf3b6e1538e592ced48a8e46be"),
          ("NATIVE-PROOF.json","PUBLIC-FILES.json"), integrity=True),
    Check("prior-v23-clean-proof", "integration/release-clean-proof", "digest",
          ("fecf204faeb132a12051708d31850e7b2aa97cd5097ff3e0e2f3d42ec71b6c29",),
          ("4048eb7-proof.json",), integrity=True),
    Check("fluid-surface-synthetic", "core/fluid-surface-lab", "node",
          ("--test","surface.test.mjs"), ("surface.mjs","surface.test.mjs","README.md","LICENSE","measure.mjs","measurement-1.json","measurement-2.json","NATIVE-PROOF.json","SHA256SUMS")),
    Check("fluid-surface-native-evidence", "core/fluid-surface-lab", "digest",
          ("549413901a973d17d86bf3d874a673313c45f66326fe0e6a14aa81c597f32fac","acd7424e3bf1c1a483fe82cdba42eca3cb780b3fcfe12c7d6e5372557e0a53e2"),
          ("NATIVE-PROOF.json","SHA256SUMS"), integrity=True),
    Check("capability-discovery-synthetic", "integration/capability-discovery-lab", "python",
          ("-m","unittest","-v","test_discovery"), ("discovery.py","test_discovery.py","LICENSE","README.md","SHA256SUMS",
          "sample/output.json","sample/receipts.json","sample/registry.json","sample/request.json"), isolated=True),
    Check("capability-discovery-digest", "integration/capability-discovery-lab", "digest",
          ("8588a5d2c1986cb5f7a712f8b7c64366a157669631510cba8549f2c2cb744d84",), ("SHA256SUMS",), integrity=True),
    Check("voice-continuity-synthetic", "integration/voice-continuity-lab", "python",
          ("-m","unittest","-v","test_continuity"), ("continuity.py","test_continuity.py","README.md","LICENSE","test-results.txt","MEASURED-PROOF.json","SHA256SUMS"), isolated=True),
    Check("voice-continuity-digest", "integration/voice-continuity-lab", "digest",
          ("514caa76be51e20872d0173e0f1444f06bad99a3a2159655e3746f8449dccd04","9f497741ebae100e13864f4f83886379b0983d73d5f0c16462ecc1e4b1ed3bc5"), ("MEASURED-PROOF.json","SHA256SUMS"), integrity=True),
    Check("library-discovery-evidence", "integration/library-discovery-20270102", "digest",
          ("d662c6d3d9ed00fb530ecbb59ec160e80d536f7af520dda54b78bbfadb5494bf","643e075f74d5a1ba43954f5d35c712065b5bfc81474a307bb242b4b457204855"), ("REVIEW-AR.md","DAILY-DISCOVERY.json"), integrity=True),
    Check("prior-v24-clean-proof", "integration/release-clean-proof", "digest",
          ("f9324a5c7f1774c374c7bfbc2ca8d9295de0fd1e8f9d67e49798de23368d2647",), ("4e1dc8c-proof.json",), integrity=True),
    Check("evidence-packet-synthetic", "integration/evidence-packet-lab", "python",
          ("-m","unittest","-v","test_evidence_packet"), ("evidence_packet.py","test_evidence_packet.py","README.md","LICENSE","benchmark.py","BENCHMARK.json","MEASURED-PROOF.json","PUBLIC-FILES.json"), isolated=True),
    Check("evidence-packet-digest", "integration/evidence-packet-lab", "digest",
          ("b8b99fe5e6bc17bf4de9cb6e2c3afe6189331d9f2aeb16878fa48c713f1b0558","c9a11e578c1408dd10c2ca6b53ee1158456a1bc876678f8bd2574872f6960e37"), ("MEASURED-PROOF.json","PUBLIC-FILES.json"), integrity=True),
    Check("topic-candidate-synthetic", "integration/topic-candidate-lab", "python",
          ("-m","unittest","-v","test_topic_candidates"), ("topic_candidates.py","test_topic_candidates.py","benchmark.py","benchmark-receipt.json","ACTUAL-PUBLIC-PROOF.json","README.md","LICENSE","SHA256SUMS"), isolated=True),
    Check("topic-candidate-digest", "integration/topic-candidate-lab", "digest",
          ("2f41097a4c7326fa1cdbb131492c5e0f4e6c75ca9f79c8300b53c5a50e4da795","9c8ee8786805fbfe8363da3f9c57921fde48899b6c103191171d1f0c37ac3e6a"), ("ACTUAL-PUBLIC-PROOF.json","SHA256SUMS"), integrity=True),
    Check("tool-followups-review", "integration/tool-followups-20270102", "digest",
          ("aec1eb681a8dc5208271ee5a2d8767eae53e523e73ceabd5bc5cda9cbac013d2",), ("REVIEW-AR.md",), integrity=True),
    Check("prior-v25-clean-proof", "integration/release-clean-proof", "digest",
          ("5c044b30174a84ddf7dcce92ac340aafd2a72402e9f7d2132e9f3ec1d96f90cf",), ("eb96323-proof.json",), integrity=True),
    Check("release-preflight", "integration/release-preflight", "python",
          ("-m","unittest","-v","test_release_preflight"),
          ("release_preflight.py","audit_clean.py","test_release_preflight.py")),
    Check("runner-negative", "integration", "python", ("-m","unittest","-v","test_check_all"),
          ("check_all.py","test_check_all.py")),
    Check("native-segment-reuse", "performance/segment-reuse", "python",
          ("-m","unittest","-v","test_segment_reuse"),
          ("segment_reuse.py","test_segment_reuse.py"), native=True, isolated=True),
)
FIXED_INPUTS = ("integration/scene-contract.json",
                "core/realism-lab/evidence/measurements.json",
                "core/realism-lab-v2/evidence/measurements.json",
                "core/camera-visual-lab/adapter.mjs",
                "pbr-studio-demo.html","vendor/sources/three/build/three.module.js",
                "vendor/sources/three/build/three.core.js",
                "foil-hero-A.html","foil-hero-B.html","foil-hero-C.html",
                "foil-feed-D.html","foil-feed-E.html","foil-spool-hook.html",
                "window-surface.html","window-cavity.html","window-wipe-surface.html",
                "window-wipe-cavity.html","window-wipe-compare.html")
# Fixed root-level demo identity; never opened by browser or subprocess.
# Historical field name kept for report compatibility; includes window demos in V18.
FOIL_DEMO_PINS = {'foil-hero-A.html': 'ea4c96c96ba1a847a05eea3914305aff88a121c99870bde66239c3030108807d', 'foil-hero-B.html': 'd643cb071d8c283ba8fd1a0607847ac6a3b5fdf993b6b9340ae28e0de671fda6', 'foil-hero-C.html': '47818efba996e54a230b98c8da2ddf6b59f71fed657e5f2f7282183ebffc623a', 'foil-feed-D.html': '2acf4180bb7405efb78c608dd3e03a86f8b33fa2257b571473859877119b0cd2', 'foil-feed-E.html': '040a435ef7b79806677518c5c2b0405128f01846817e21840ff75f3636d46715', 'foil-spool-hook.html': '906020d6eeeb698e02a761f87116e403d8f75eae3925aed3455614859164297f', 'window-surface.html': '49b32a4e4b24d872238f22b63ab020d9dc30781abe82f7d4f988a4e511932248', 'window-cavity.html': 'b2efc5b5b2c52638063b3cc3029db99581bed57e4346d00f3915dbc3600acf4e', 'window-wipe-surface.html': 'd0c3b4068fa702720da8ed1c58f430fd32a3b426c987238dd4fb72fe5d91d9e9', 'window-wipe-cavity.html': '5d71217d068820982cf1274dc335e1df37261881acb5043202cfd040c3252874', 'window-wipe-compare.html': '4b3232bd464caf3154c35c37be1a41303bb02c999bd4129f9b89a74428e04950'}
NATIVE_INPUTS = ("core/realism-lab/evidence/dot-realism-baseline.mp4",
                 "core/realism-lab/evidence/dot-realism-enhanced.mp4")
GENERATED_EVIDENCE = ("performance/benchmark.json","performance/mesh-preflight/benchmark.json",
                      "integration/scene-planner/benchmark.json","integration/work-budget-lab/benchmark.json",
                      "integration/receipt-planning-lab/benchmark.json",
                      "integration/hybrid-inference-lab/example-report.json")
NATIVE_EVIDENCE = ("performance/segment-reuse/benchmark.json",
                   "performance/segment-reuse/native-A-then-B.mp4")
PROTECTED_PRIOR = GENERATED_EVIDENCE + NATIVE_EVIDENCE + (
    "core/path-lab/evidence.json","core/path-lab/test-evidence.log",
    "core/path-visual-lab/evidence/three-frame-strip.png",
    "core/camera-lab/evidence.json","core/camera-lab/test-evidence.log",
    "integration/check-all-result.json","integration/check-all-native-result.json",
    "integration/check-all-isolated-result.json","integration/check-all-isolated-native-result.json",
    "integration/check-all-v3-result.json","integration/check-all-v3-native-result.json",
    "integration/check-all-v4-result.json","integration/check-all-v4-native-result.json",
    "integration/check-all-v5-result.json","integration/check-all-v5-native-result.json",
    "integration/check-all-v6-focused.json","integration/check-all-v6-result.json",
    "integration/check-all-v6-native-result.json",
    "core/composition-lab/evidence.json","core/composition-lab/test-evidence.log",
    "integration/storyboard-lab/fixture.json","integration/storyboard-lab/fixture-result.json",
    "integration/storyboard-lab/test-results.txt",
    "integration/check-all-v7-result.json","integration/check-all-v7-native-result.json",
    "integration/release-preflight/actual-snapshot-summary.json",
    "integration/release-preflight/actual-clean-audit-summary.json",
    "integration/release-preflight/actual-clean-proof-envelope.json",
    "integration/release-preflight/test-results.txt",
    "integration/check-all-v8-result.json","integration/check-all-v8-native-result.json",
    "integration/release-clean-proof/3958061-proof.json",
    "integration/live-studio-adapter/benchmark.json",
    "integration/tool-selection-lab/test-results.txt",
    "integration/studio-camera-pilot/test-results.txt",
    "integration/check-all-v9-result.json","integration/check-all-v9-native-result.json",
    "integration/release-clean-proof/b7c31a2-proof.json",
    "integration/live-studio-adapter/historical-pilot-identity.json",
    "integration/live-studio-adapter/preexecution-verification.json",
    "integration/live-studio-adapter/trust-tests.txt",
    "integration/check-all-v10-result.json","integration/check-all-v10-native-result.json",
    "integration/release-clean-proof/f5b43d2-proof.json",
    "integration/check-all-v11-result.json","integration/check-all-v11-native-result.json",
    "integration/check-all-v12-result.json","integration/check-all-v12-native-result.json",
    "integration/check-all-v13-result.json","integration/check-all-v13-native-result.json",
    "integration/release-clean-proof/0e752cf-proof.json",
    "integration/check-all-v14-result.json","integration/check-all-v14-native-result.json",
    "integration/check-all-v15-result.json","integration/check-all-v15-native-result.json",
    "integration/release-clean-proof/54b03e0-proof.json",
    "integration/check-all-v16-result.json","integration/check-all-v16-native-result.json",
    "integration/release-clean-proof/0a0e924-proof.json",
    "integration/check-all-v17-result.json","integration/check-all-v17-native-result.json",
    "integration/release-clean-proof/bf702a6-proof.json",
    "integration/check-all-v18-result.json","integration/check-all-v18-native-result.json",
    "integration/release-clean-proof/0969829-proof.json")


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def regular_local(root, relative):
    path = root / relative
    if any(part in ("", ".", "..") for part in Path(relative).parts) or Path(relative).is_absolute():
        raise ValueError("unsafe check input")
    resolved = path.resolve(strict=True)
    if not resolved.is_relative_to(root) or resolved != path or not path.is_file():
        raise ValueError(f"nonregular, nonlocal or symlink check input: {relative}")
    return path


def inventory(root, checks, native):
    names = set(FIXED_INPUTS) | set(PROTECTED_PRIOR)
    if native:
        names.update(NATIVE_INPUTS)
    for check in checks:
        for name in check.files:
            names.add(f"{check.cwd}/{name}")
    return {name:digest(regular_local(root,name)) for name in sorted(names)}


def stage_fixture(root, isolated_root, check):
    """Copy only fixed source closure; no existing benchmarks or media outputs."""
    names = [f"{check.cwd}/{name}" for name in check.files]
    if check.name == "scene-plan":
        names.extend(FIXED_INPUTS)
    if check.name == "receipt-planning":
        names.extend(("performance/shot_cache.py","performance/raw_pipe.py",
                      "integration/work-budget-lab/work_budget.py"))
    if check.name == "live-studio-boundary":
        names.extend(("integration/receipt-planning-lab/receipt_adapter.py",
                      "performance/shot_cache.py","integration/work-budget-lab/work_budget.py"))
    if check.name == "manager-replay-portable-boundary":
        names.extend(("integration/agent-handoff-lab/handoff.py",
                      "integration/live-studio-adapter/trusted-source-manifest.json",
                      "integration/live-studio-adapter/hardened-reference-replay.json",
                      "integration/live-studio-adapter/benchmark.json",
                      "integration/release-clean-proof/f5b43d2-proof.json",
                      "integration/title-contrast-lab/evidence/c011-adjacent-proxy.json"))
    if check.name == "atomic-admission-private-fixture":
        names.extend(("integration/admission-lab/admission.py",))
    if check.name == "glyph-capture-boundary":
        names.extend(("integration/title-contrast-lab/title_contrast.py",))
    if check.native:
        names.extend(NATIVE_INPUTS)
    for name in names:
        src = regular_local(root, name)
        target = isolated_root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, target)
        if digest(src) != digest(target):
            raise ValueError(f"isolated copy mismatch: {name}")


def clean_env():
    # Do not inherit tokens, NODE_OPTIONS, Python path, or proxy variables.
    return {"PATH":os.environ.get("PATH","/usr/bin:/bin"),"LANG":"C.UTF-8","TZ":"Asia/Amman",
            "PYTHONDONTWRITEBYTECODE":"1","PYTHONNOUSERSITE":"1","OMP_NUM_THREADS":"1",
            "OPENBLAS_NUM_THREADS":"1"}


def executable(name):
    value = sys.executable if name == "python" else shutil.which(name)
    if not value:
        raise FileNotFoundError(name)
    return str(Path(value).resolve(strict=True))


def run_check(check, root, *, run=subprocess.run):
    start = time.monotonic()
    row = {"name":check.name,"status":"FAIL","exit_code":None}
    try:
        cwd = (root / check.cwd).resolve(strict=True)
        if not cwd.is_relative_to(root) or cwd != root / check.cwd or not cwd.is_dir():
            raise ValueError("nonlocal or linked check directory")
        for file in check.files:
            regular_local(root, f"{check.cwd}/{file}")
        if check.executable=="digest":
            # Fixed allowlisted relative paths and pinned hashes only; no manifest
            # supplied pathname is followed and no subprocess/renderer starts.
            if len(check.files)!=len(check.args) or any(not re.fullmatch(r"[0-9a-f]{64}",x) for x in check.args):
                raise ValueError("invalid pinned digest check")
            actual={f:digest(regular_local(root,f"{check.cwd}/{f}")) for f in check.files}
            if actual!=dict(zip(check.files,check.args)):
                raise ValueError("pinned evidence digest mismatch")
            row.update({"exit_code":0,"status":"PASS","digest_only":True,
                        "verified_sha256":actual,"output_tail":"digest identity only; no process executed"})
        else:
            command = [executable("nice"),"-n","15",executable(check.executable),*check.args]
            child = run(command, cwd=cwd, env=clean_env(), stdout=subprocess.PIPE,
                        stderr=subprocess.STDOUT, timeout=TIMEOUT, text=True, check=False)
            row.update({"exit_code":child.returncode,"output_tail":child.stdout[-4000:] if child.stdout else "",
                        "status":"PASS" if child.returncode == 0 else "FAIL"})
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        row["error"] = f"{type(exc).__name__}: {exc}"
    row["elapsed_seconds"] = round(time.monotonic()-start,6)
    return row


def execute(native=False):
    root = ROOT.resolve()
    chosen = [c for c in CHECKS if native or not c.native]
    report = {"scope":"LOCAL_LAB_ONLY: synthetic encoding and optional stream-copy native proof, no new native render",
              "native_segment_requested":native,"all_pass":False,"production_ready":False,
              "quarantine_execution":"NOT_ATTEMPTED","tracked_evidence_policy":"read-only; fixture outputs isolated in temporary tree","checks":[]}
    start = time.monotonic()
    try:
        report["input_sha256_before"] = inventory(root,chosen,native)
        demo_hashes = {name:report["input_sha256_before"][name] for name in FOIL_DEMO_PINS}
        if demo_hashes != FOIL_DEMO_PINS:
            raise ValueError("fixed demo digest mismatch")
        report["foil_demo_sha256"] = demo_hashes
        contract = json.loads(regular_local(root,"integration/scene-contract.json").read_text())
        if contract["fps"] != 30 or contract["output"]["crf"] != 18 or contract["quality"]["music"] is not False:
            raise ValueError("unexpected baseline quality contract")
        integrity_pass = True
        with tempfile.TemporaryDirectory(prefix="dot-lab-check-") as temporary:
            isolated_root = Path(temporary).resolve()
            for check in chosen:
                if not check.integrity and not integrity_pass:
                    report["checks"].append({"name":check.name,"status":"HOLD_INTEGRITY_FAILURE","exit_code":None})
                    continue
                if check.isolated:
                    stage_fixture(root,isolated_root,check)
                row = run_check(check,isolated_root if check.isolated else root)
                row["isolated_fixture_output"] = check.isolated
                report["checks"].append(row)
                if check.integrity and row["status"] != "PASS":
                    integrity_pass = False
            report["input_sha256_after"] = inventory(root,chosen,native)
            report["input_hashes_stable"] = report["input_sha256_before"] == report["input_sha256_after"]
            successful = report["input_hashes_stable"] and all(c["status"]=="PASS" for c in report["checks"])
            if successful:
                evidence = GENERATED_EVIDENCE + (NATIVE_EVIDENCE if native else ())
                report["generated_evidence_sha256"] = {name:digest(regular_local(isolated_root,name)) for name in evidence}
                report["generated_evidence_json"] = {name:json.loads(regular_local(isolated_root,name).read_text()) for name in evidence if name.endswith(".json")}
                report["generated_binary_evidence"] = {name:{"bytes":regular_local(isolated_root,name).stat().st_size,
                    "sha256":report["generated_evidence_sha256"][name]} for name in evidence if not name.endswith(".json")}
            report["all_pass"] = successful
    except (OSError, ValueError, KeyError, TypeError) as exc:
        report["error"] = f"{type(exc).__name__}: {exc}"
    report["elapsed_seconds"] = round(time.monotonic()-start,6)
    report["optional_skipped"] = [] if native else ["native-segment-reuse"]
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--native",action="store_true",help="also run pre-existing native segment exact-copy proof (no re-render)")
    args=p.parse_args()
    report=execute(args.native)
    print(json.dumps(report,indent=2,sort_keys=True))
    return 0 if report["all_pass"] else 1


if __name__=="__main__":
    raise SystemExit(main())

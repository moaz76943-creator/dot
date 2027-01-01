"""Strict offline scene-plan preflight and lab routing; no rendering or publishing (MIT)."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MAX_JSON = 1 << 20
MAX_SHOTS = 80
MAX_DEPS = 256
ID = re.compile(r"[A-Za-z][A-Za-z0-9_.-]{0,63}\Z")
SHA = re.compile(r"[0-9a-f]{64}\Z")
ALLOWED_LICENSES = {"MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC",
                    "OFL-1.1", "CC0-1.0", "LicenseRef-Owner-Original",
                    "LicenseRef-Owner-App"}
PURPOSES = {"layout_check", "native_review", "detail_check"}
CAMERAS = {"locked", "dolly", "orbit", "pan", "macro_push", "tracked"}
PLAN_FIELDS = {"contract_version", "fps", "output", "total_frames", "shots",
               "dependencies", "runtime_ids"}
SHOT_EXTRA_FIELDS = {"purpose"}
DEP_FIELDS = {"id", "sha256"}
REGISTRY_FIELDS = {"id", "sha256", "kind", "origin", "license", "source_record_sha256",
                   "verified", "commercial_allowed"}
KINDS = {"asset", "runtime"}
ORIGINS = {"owner_original", "owner_app_current", "open_source", "cc0"}


class PlanError(ValueError):
    pass


def _unique(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise PlanError("duplicate JSON member")
        out[k] = v
    return out


def _constant(_):
    raise PlanError("nonfinite JSON")


def parse_json(payload):
    """Accept JSON data only; never read caller-supplied file paths."""
    if type(payload) not in (str, bytes) or len(payload) > MAX_JSON:
        raise PlanError("bounded JSON payload required")
    if type(payload) is str and len(payload.encode("utf-8")) > MAX_JSON:
        raise PlanError("JSON byte limit")
    try:
        return json.loads(payload, object_pairs_hook=_unique, parse_constant=_constant)
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise PlanError("invalid JSON") from exc


def _fixed_local(relative):
    # Only module-owned fixed, non-user paths.
    return parse_json((ROOT / relative).read_bytes())


def load_rules():
    contract = _fixed_local("integration/scene-contract.json")
    evidence = _fixed_local("core/realism-lab-v2/evidence/measurements.json")
    first = _fixed_local("core/realism-lab/evidence/measurements.json")
    if (contract["fps"] != 30 or contract["output"] !=
            {"width":1080,"height":1920,"codec":"h264","pix_fmt":"yuv420p","crf":18}
            or contract["quality"]["music"] is not False):
        raise PlanError("unexpected lab contract")
    if (evidence["frames"] != 60 or evidence["resolution"] != [1080,1920]
            or evidence["fps"] != 30 or evidence["workers"] != 1
            or first["frames"] != 60 or first["gpu"] is not False
            or evidence["production_ready"] is not False or first["production_ready"] is not False
            or evidence["render_seconds"]["B"] != first["enhanced"]["renderer_s"]):
        raise PlanError("incompatible measured reference evidence")
    return contract, evidence


def expect(ok, message):
    if not ok:
        raise PlanError(message)


def fields(value, keys, name):
    expect(type(value) is dict and set(value) == set(keys), f"{name}: unexpected or missing fields")


def enum(value, allowed, name):
    expect(type(value) is str and value in allowed, f"{name}: unknown enum")
    return value


def token(value, name):
    expect(type(value) is str and ID.fullmatch(value) is not None, f"{name}: invalid ID")
    return value


def digest(value, name):
    expect(type(value) is str and SHA.fullmatch(value) is not None, f"{name}: invalid SHA256")
    return value


def bounded_list(value, name, maximum, minimum=1):
    expect(type(value) is list and minimum <= len(value) <= maximum, f"{name}: invalid array size")
    return value


def distinct_tokens(value, name, maximum, minimum=1):
    result = [token(item, name) for item in bounded_list(value, name, maximum, minimum)]
    expect(len(result) == len(set(result)), f"{name}: duplicate IDs")
    return result


def text_label(value, name):
    # Metadata for human interpretation only, never source code or paths.
    expect(type(value) is str and 8 <= len(value.strip()) <= 180
           and not any(ord(c) < 32 or c in "<>{}`\\" for c in value)
           and len(value.split()) >= 2 and not re.search(r"(https?://|file:|/tmp/|\.\./)", value, re.I),
           f"{name}: plain descriptive action/result required")
    return value.strip()


def registry_index(registry):
    """Trusted registry is provided by caller, not extracted from a plan."""
    result = {}
    for row in bounded_list(registry, "provenance registry", MAX_DEPS):
        fields(row, REGISTRY_FIELDS, "registry entry")
        name = token(row["id"], "registry ID")
        expect(name not in result, "duplicate provenance ID")
        digest(row["sha256"], "registry hash")
        digest(row["source_record_sha256"], "provenance evidence SHA")
        enum(row["kind"], KINDS, "provenance kind")
        enum(row["origin"], ORIGINS, "provenance origin")
        enum(row["license"], ALLOWED_LICENSES, "license")
        expect(row["verified"] is True and row["commercial_allowed"] is True, "unverified owner/usage rights")
        if row["origin"] == "owner_app_current":
            expect(row["license"] == "LicenseRef-Owner-App" and row["kind"] == "asset",
                   "current UI evidence must be owner app asset")
        if row["origin"] == "cc0":
            expect(row["license"] == "CC0-1.0" and row["kind"] == "asset", "invalid CC0 provenance")
        if row["origin"] == "owner_original":
            expect(row["license"] == "LicenseRef-Owner-Original", "original asset provenance mismatch")
        if row["origin"] == "open_source":
            expect(not row["license"].startswith("LicenseRef-Owner"), "OSS license mismatch")
        result[name] = row
    return result


def choose_budget(shot, evidence):
    profile, purpose = shot["profile"], shot["purpose"]
    critical_detail = profile in {"macro_3d", "mechanism_reveal"}
    mode = ("preview" if purpose == "layout_check"
            else "detail" if purpose == "detail_check" or profile == "mechanism_reveal"
            else "balanced")
    result = {
        "budget": mode,
        "preview_only": mode == "preview",
        "preview_dimensions": [540,960] if mode == "preview" else None,
        "native_dimensions": [1080,1920], "native_crf": 18, "fps": 30,
        "reason": ("layout validation before costly native render; never delivery" if mode == "preview"
                   else "preserve fine macro/mechanism or requested detail" if mode == "detail"
                   else "standard native review; promote detail only when visible payoff requires it"),
        "expected_shot_runtime_seconds": None,
        "reference_only": None
    }
    if mode != "preview" and critical_detail:
        symbol = "C" if mode == "detail" else "B"
        result["reference_only"] = {"fixture":"native 60-frame gear comparison",
                                    "frames":60,"profile":"macro/mechanism illustration",
                                    "variant":symbol,
                                    "render_seconds":evidence["render_seconds"][symbol],
                                    "production_ready":False,
                                    "note":"observation on gear asset only; not estimated cost for this shot"}
    return result


def preflight(plan, registry):
    contract, evidence = load_rules()
    fields(plan, PLAN_FIELDS, "scene plan")
    expect(plan["contract_version"] == contract["contract_version"], "contract version drift")
    expect(type(plan["fps"]) is int and plan["fps"] == 30, "only 30fps accepted")
    fields(plan["output"], contract["output"], "output")
    expect(plan["output"] == contract["output"], "native quality contract not exact")
    for k in ("width", "height", "crf"):
        expect(type(plan["output"][k]) is int, "native dimensions/CRF must be integer")
    frames = plan["total_frames"]
    expect(type(frames) is int and 1 <= frames <= 1800, "invalid total frame count")
    trusted = registry_index(registry)
    dependencies = {}
    for row in bounded_list(plan["dependencies"], "dependencies", MAX_DEPS):
        fields(row, DEP_FIELDS, "dependency")
        k = token(row["id"], "dependency ID")
        expect(k not in dependencies, "duplicate dependency ID")
        h = digest(row["sha256"], "dependency hash")
        expect(k in trusted and trusted[k]["sha256"] == h, "dependency missing or provenance hash mismatch")
        dependencies[k] = h
    runtime_ids = distinct_tokens(plan["runtime_ids"], "runtime dependencies", MAX_DEPS)
    expect(all(k in dependencies and trusted[k]["kind"] == "runtime" for k in runtime_ids),
           "runtime closure missing or wrong kind")
    seen_shots = set()
    used_ids = set(runtime_ids)
    eligible, quarantine = [], []
    cursor = 0
    for shot in bounded_list(plan["shots"], "shots", MAX_SHOTS):
        fields(shot, set(contract["required_shot_fields"]) | SHOT_EXTRA_FIELDS, "shot")
        key = token(shot["id"], "shot ID")
        expect(key not in seen_shots, "duplicate shot ID")
        seen_shots.add(key)
        enum(shot["profile"], contract["profiles"], f"{key} profile")
        enum(shot["purpose"], PURPOSES, f"{key} purpose")
        start, end = shot["start_frame"], shot["end_frame"]
        expect(type(start) is int and type(end) is int and start == cursor and start < end <= frames,
               f"{key}: timeline gap/overlap/nonpositive/outside frame clock")
        cursor = end
        action = text_label(shot["visual_action"], "visual_action")
        result = text_label(shot["visible_result"], "visible_result")
        expect(action.casefold() != result.casefold(), "action and visible result must be distinct")
        enum(shot["camera_track"], CAMERAS, f"{key} camera_track")
        route = token(shot["renderer"], "renderer route")
        ids = distinct_tokens(shot["asset_ids"], "shot asset IDs", MAX_DEPS)
        expect(all(k in dependencies and trusted[k]["kind"] == "asset" for k in ids), "asset closure missing or wrong kind")
        if shot["profile"] == "mixed_app_ui":
            expect(any(trusted[k]["origin"] == "owner_app_current" for k in ids), "verified current app UI is required")
        used_ids.update(ids)
        entry = {"id": key, "profile": shot["profile"], "start_frame": start,
                 "end_frame": end, "frame_count": end-start, "asset_ids": ids,
                 "renderer": route, "visual_action":action, "visible_result":result,
                 "camera_track":shot["camera_track"]}
        if route != "primary":
            entry.update({"state":"HOLD_ROUTE_UNQUALIFIED","reason":"no qualified alternate renderer; no fallback chosen"})
            quarantine.append(entry)
        else:
            entry.update({"state":"READY_LAB_PLAN_ONLY","route":contract["renderer_routes"]["primary"],
                          **choose_budget(shot, evidence)})
            eligible.append(entry)
    expect(cursor == frames, "end of timeline does not match total_frames")
    expect(set(dependencies) == used_ids, "unreferenced dependency in plan")
    provenance_receipt = [trusted[k] for k in sorted(used_ids)]
    return {"state":"HOLD_PARTIAL" if quarantine else "READY_LAB_PLAN_ONLY",
            "scope":"planning preflight only; no source execution, actual runtime estimate, or production approval",
            "contract_version":contract["contract_version"],"fps":30,"total_frames":frames,
            "eligible":eligible,"quarantine":quarantine,"complete_render_ready":False,
            "native_runtime_prediction_seconds":None,
            "plan_sha256":hashlib.sha256(json.dumps(plan, sort_keys=True, separators=(",",":"), allow_nan=False).encode()).hexdigest(),
            "provenance_registry_sha256":hashlib.sha256(json.dumps(provenance_receipt, sort_keys=True, separators=(",",":"), allow_nan=False).encode()).hexdigest(),
            "caller_must_verify_actual_dependency_bytes":True}

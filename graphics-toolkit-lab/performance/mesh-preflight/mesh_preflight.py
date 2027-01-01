"""Bounded offline index-mesh preflight for trusted asset builds, MIT."""
from __future__ import annotations

import hashlib
import json
import math
import re
from collections import defaultdict

MAX_BYTES = 24 * 1024 * 1024
MAX_VERTICES = 100_000
MAX_TRIANGLES = 200_000
MAX_COORD = 1e6
MAX_ISSUES = 50
MAX_REPORT_COMPONENTS = 128
FIELDS = {"vertices", "triangles", "normals", "uvs", "material_groups", "face_materials"}


class DescriptorError(ValueError):
    pass


def _unique_object(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise DescriptorError(f"duplicate JSON member {k!r}")
        out[k] = v
    return out


def _reject_constant(value):
    raise DescriptorError(f"nonfinite JSON token {value}")


def load_descriptor(payload):
    """Parse supplied text/bytes only. Never opens a path or follows a URI."""
    if not isinstance(payload, (str, bytes)):
        raise DescriptorError("expected JSON data, not filename")
    if len(payload) > MAX_BYTES:
        raise DescriptorError("descriptor byte limit")
    if isinstance(payload, str) and len(payload.encode("utf-8")) > MAX_BYTES:
        raise DescriptorError("descriptor byte limit")
    try:
        data = json.loads(payload, object_pairs_hook=_unique_object, parse_constant=_reject_constant)
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise DescriptorError("invalid JSON descriptor") from exc
    if not isinstance(data, dict):
        raise DescriptorError("descriptor must be a JSON object")
    return data


def _array(data, key, length, limit, required=True):
    if key not in data and not required:
        return None
    rows = data.get(key)
    if type(rows) is not list or not rows or len(rows) > limit:
        raise DescriptorError(f"invalid {key} array size")
    if length is not None and any(type(row) is not list or len(row) != length for row in rows):
        raise DescriptorError(f"{key} row arity: required {length}")
    return rows


def _vectors(rows, name):
    if any(type(v) not in (int, float) or not -MAX_COORD <= v <= MAX_COORD
           or not math.isfinite(v) for row in rows for v in row):
        raise DescriptorError(f"{name} contains nonnumeric, nonfinite or oversized coordinate")
    return [tuple(float(v) for v in row) for row in rows]


def _sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0])


def _material_id(value):
    if type(value) is not str or not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", value):
        raise DescriptorError("material ID must be 1–64 simple identifier characters")
    return value


def _materials(data, count):
    if "face_materials" in data and "material_groups" in data:
        raise DescriptorError("choose face_materials or material_groups, not both")
    if "face_materials" in data:
        rows = _array(data, "face_materials", None, MAX_TRIANGLES)
        if len(rows) != count:
            raise DescriptorError("face_materials count mismatch")
        return [_material_id(name) for name in rows]
    if "material_groups" not in data:
        return None
    groups = _array(data, "material_groups", None, min(count, MAX_TRIANGLES))
    rows = [None] * count
    next_face = 0
    for item in groups:
        if type(item) is not dict or set(item) != {"material", "start_face", "face_count"}:
            raise DescriptorError("invalid material group schema")
        start, n = item["start_face"], item["face_count"]
        material = _material_id(item["material"])
        if type(start) is not int or type(n) is not int or n < 1 or start != next_face or start + n > count:
            raise DescriptorError("material groups must cover faces in order without gap or overlap")
        rows[start:start + n] = [material] * n
        next_face = start + n
    if next_face != count:
        raise DescriptorError("incomplete material group coverage")
    return rows


def _digest(obj):
    return hashlib.sha256(json.dumps(obj, allow_nan=False, separators=(",", ":"), sort_keys=True).encode()).hexdigest()


def _bounds(vertices, indices):
    axes = list(zip(*(vertices[i] for i in indices)))
    return {"min": [min(axis) for axis in axes], "max": [max(axis) for axis in axes]}


class _Union:
    def __init__(self, n):
        self.parent = list(range(n))
        self.size = [1] * n

    def find(self, a):
        while self.parent[a] != a:
            self.parent[a] = self.parent[self.parent[a]]
            a = self.parent[a]
        return a

    def add(self, a, b):
        a, b = self.find(a), self.find(b)
        if a == b:
            return
        if self.size[a] < self.size[b]:
            a, b = b, a
        self.parent[b] = a
        self.size[a] += self.size[b]


def inspect_mesh(data, *, allow_open=False, expected_components=None, require_outward=False,
                 area_relative_tol=1e-12, normal_tol=0.02):
    """Analyze triangle topology by exact vertex indices; returns bounded diagnostics.
    Invalid schema raises DescriptorError; invalid geometry returns pass=False.
    Relative-area threshold is cross magnitude / longest edge squared.
    """
    if type(data) is not dict or set(data) - FIELDS:
        raise DescriptorError("unknown descriptor fields or non-object")
    if type(allow_open) is not bool or type(require_outward) is not bool:
        raise DescriptorError("boolean policy flags required")
    if expected_components is not None and (type(expected_components) is not int or expected_components < 1):
        raise DescriptorError("positive expected_components required")
    if not 0 <= area_relative_tol <= 1e-4 or not 0 <= normal_tol <= 0.1:
        raise DescriptorError("invalid tolerance")
    vertices = _vectors(_array(data, "vertices", 3, MAX_VERTICES), "vertices")
    faces = _array(data, "triangles", 3, MAX_TRIANGLES)
    normals_raw = _array(data, "normals", 3, MAX_VERTICES, required=False)
    uvs_raw = _array(data, "uvs", 2, MAX_VERTICES, required=False)
    normals = _vectors(normals_raw, "normals") if normals_raw is not None else None
    uvs = _vectors(uvs_raw, "uvs") if uvs_raw is not None else None
    for name, attrib in (("normals", normals), ("uvs", uvs)):
        if attrib is not None and len(attrib) != len(vertices):
            raise DescriptorError(f"{name} per-vertex count mismatch")
    materials = _materials(data, len(faces))
    issues = []
    issue_counts = defaultdict(int)

    def issue(code, **details):
        issue_counts[code] += 1
        if len(issues) < MAX_ISSUES:
            issues.append({"code": code, **details})

    if normals is not None:
        for i, v in enumerate(normals):
            if abs(math.sqrt(_dot(v, v)) - 1) > normal_tol:
                issue("invalid_unit_normal", vertex=i)
    edges = defaultdict(list)
    unique_faces = set()
    used = set()
    valid_faces = []
    for i, row in enumerate(faces):
        if any(type(x) is not int or x < 0 or x >= len(vertices) for x in row):
            issue("index_out_of_range", face=i)
            continue
        a, b, c = row
        if len({a, b, c}) < 3:
            issue("repeated_triangle_index", face=i)
            continue
        signature = tuple(sorted(row))
        if signature in unique_faces:
            issue("duplicate_face", face=i)
            continue
        unique_faces.add(signature)
        v, w, z = vertices[a], vertices[b], vertices[c]
        ab, ac, bc = _sub(w, v), _sub(z, v), _sub(z, w)
        longest2 = max(_dot(e, e) for e in (ab, ac, bc))
        cross = _cross(ab, ac)
        if longest2 == 0 or math.sqrt(_dot(cross, cross)) <= area_relative_tol * longest2:
            issue("zero_or_near_zero_area", face=i)
            continue
        k = len(valid_faces)
        valid_faces.append((a, b, c))
        used.update(row)
        for x, y in ((a, b), (b, c), (c, a)):
            edges[(min(x, y), max(x, y))].append((k, 1 if x < y else -1))

    topology = _Union(len(valid_faces))
    boundary, nonmanifold, inconsistent = [], [], []
    for edge, adjacent in edges.items():
        for fi, _ in adjacent[1:]:
            topology.add(adjacent[0][0], fi)
        if len(adjacent) == 1:
            boundary.append(edge)
        elif len(adjacent) != 2:
            nonmanifold.append(edge)
            issue("nonmanifold_edge", edge=edge, multiplicity=len(adjacent))
        elif adjacent[0][1] == adjacent[1][1]:
            inconsistent.append(edge)
            issue("inconsistent_winding", edge=edge)
    if boundary and not allow_open:
        issue("open_boundary", count=len(boundary), example=boundary[0])
    components = defaultdict(list)
    for fi in range(len(valid_faces)):
        components[topology.find(fi)].append(fi)
    if expected_components is not None and len(components) != expected_components:
        issue("component_count_mismatch", actual=len(components), expected=expected_components)
    if len(valid_faces) == 0:
        issue("no_valid_triangles")
    dirty = set()
    for edge in boundary + nonmanifold + inconsistent:
        dirty.update(topology.find(fi) for fi, _ in edges[edge])
    comp_reports = []
    # Valid component volume is computed in a local coordinate system to avoid
    # large-coordinate cancellation. Nested shells/self-intersections need separate analysis.
    schema_geometry_clean = len(valid_faces) == len(faces)
    for component_number, (root, members) in enumerate(components.items()):
        ids = {j for fi in members for j in valid_faces[fi]}
        bound = _bounds(vertices, ids)
        closed_consistent = root not in dirty and schema_geometry_clean
        result = {"faces": len(members), "vertices": len(ids), "bounds": bound,
                  "closed_consistent": closed_consistent, "signed_volume": None}
        if closed_consistent:
            anchor = tuple((lo + hi) / 2 for lo, hi in zip(bound["min"], bound["max"]))
            terms = []
            for fi in members:
                a, b, c = (_sub(vertices[j], anchor) for j in valid_faces[fi])
                terms.append(_dot(a, _cross(b, c)) / 6)
            volume = math.fsum(terms)
            result["signed_volume"] = volume
            span = max(hi - lo for lo, hi in zip(bound["min"], bound["max"]))
            if abs(volume) <= 1e-12 * span ** 3:
                issue("zero_or_near_zero_closed_volume", component=component_number)
            elif require_outward and volume < 0:
                issue("inward_winding", component=component_number)
        if len(comp_reports) < MAX_REPORT_COMPONENTS:
            comp_reports.append(result)
    result = {
        "pass": not issue_counts, "scope": "OFFLINE_INDEX_MESH_PREFLIGHT_ONLY",
        "vertices": len(vertices), "triangles": len(faces), "valid_triangles": len(valid_faces),
        "unused_vertices": len(vertices) - len(used), "unique_edges": len(edges),
        "boundary_edges": len(boundary), "nonmanifold_edges": len(nonmanifold),
        "inconsistent_edges": len(inconsistent), "components": len(components),
        "bounds": _bounds(vertices, range(len(vertices))), "component_reports": comp_reports,
        "component_reports_truncated": len(components) > len(comp_reports),
        "issues": issues, "issue_counts": dict(issue_counts),
        "attribute_contract": {
            "vertex_positions_sha256": _digest(vertices), "triangles_sha256": _digest(faces),
            "normals_sha256": _digest(normals) if normals is not None else None,
            "uvs_sha256": _digest(uvs) if uvs is not None else None,
            "face_materials_sha256": _digest(materials) if materials is not None else None,
        },
    }
    return result


def verify_preserved(before, after, *, fields=("normals_sha256", "uvs_sha256", "face_materials_sha256")):
    """Exact order/value preservation for fields present before build. Not a remap test."""
    if not before["pass"] or not after["pass"]:
        raise DescriptorError("cannot certify attributes of failed mesh")
    keys = before["attribute_contract"]
    for k in fields:
        if k not in keys or k not in after["attribute_contract"]:
            raise DescriptorError(f"unknown attribute contract key {k}")
    changed = [k for k in fields if keys[k] is not None and keys[k] != after["attribute_contract"][k]]
    return {"pass": not changed, "changed_or_removed": changed}

"""Procedural fixtures only: no imported meshes or third-party tool execution."""
import copy
import json
from pathlib import Path
import time
import unittest

from mesh_preflight import DescriptorError, inspect_mesh, load_descriptor, verify_preserved


def cube(dx=0, dy=0, dz=0):
    vertices = [[dx+x, dy+y, dz+z] for x, y, z in
                [(0,0,0),(1,0,0),(1,1,0),(0,1,0),(0,0,1),(1,0,1),(1,1,1),(0,1,1)]]
    faces = [[0,2,1],[0,3,2],[4,5,6],[4,6,7],[0,1,5],[0,5,4],
             [1,2,6],[1,6,5],[2,3,7],[2,7,6],[3,0,4],[3,4,7]]
    return {"vertices": vertices, "triangles": faces}


def join(meshes):
    result = {"vertices": [], "triangles": []}
    for mesh in meshes:
        offset = len(result["vertices"])
        result["vertices"].extend(mesh["vertices"])
        result["triangles"].extend([[i+offset for i in tri] for tri in mesh["triangles"]])
    return result


class TestMesh(unittest.TestCase):
    def test_cube(self):
        r = inspect_mesh(cube(), expected_components=1, require_outward=True)
        self.assertTrue(r["pass"])
        self.assertEqual((r["vertices"], r["triangles"], r["unique_edges"], r["boundary_edges"]), (8,12,18,0))
        self.assertAlmostEqual(r["component_reports"][0]["signed_volume"], 1.0)
        moved = inspect_mesh(cube(999_000, -998_999, 543_000))
        self.assertAlmostEqual(moved["component_reports"][0]["signed_volume"], 1.0)

    def test_open_surface_allowed_or_rejected(self):
        plane = {"vertices": [[0,0,0],[1,0,0],[1,1,0],[0,1,0]], "triangles": [[0,1,2],[0,2,3]]}
        self.assertFalse(inspect_mesh(plane)["pass"])
        r = inspect_mesh(plane, allow_open=True, expected_components=1)
        self.assertTrue(r["pass"])
        self.assertEqual(r["boundary_edges"], 4)
        self.assertIsNone(r["component_reports"][0]["signed_volume"])

    def test_duplicate_degenerate_invalid_index(self):
        m = cube()
        m["triangles"].extend([[1,2,0],[0,0,3],[0,1,100],[0,2,8]])
        m["vertices"].append([0.5,0.5,0])
        r = inspect_mesh(m)
        self.assertFalse(r["pass"])
        for code in ("duplicate_face", "repeated_triangle_index", "index_out_of_range", "zero_or_near_zero_area"):
            self.assertIn(code, r["issue_counts"])
        self.assertIsNone(r["component_reports"][0]["signed_volume"])

    def test_nonmanifold_edge(self):
        m = cube()
        m["vertices"].append([0.5,-1,-1])
        m["triangles"].append([0,1,8])
        r = inspect_mesh(m, allow_open=True)
        self.assertFalse(r["pass"])
        self.assertGreaterEqual(r["nonmanifold_edges"], 1)

    def test_winding(self):
        m = cube()
        m["triangles"][0].reverse()
        r = inspect_mesh(m)
        self.assertFalse(r["pass"])
        self.assertGreater(r["inconsistent_edges"],0)
        self.assertIsNone(r["component_reports"][0]["signed_volume"])
        inv = cube()
        for f in inv["triangles"]:
            f.reverse()
        r = inspect_mesh(inv)
        self.assertTrue(r["pass"])
        self.assertAlmostEqual(r["component_reports"][0]["signed_volume"], -1)
        self.assertFalse(inspect_mesh(inv, require_outward=True)["pass"])

    def test_disconnected_components(self):
        m = join([cube(), cube(3)])
        r = inspect_mesh(m, expected_components=2)
        self.assertTrue(r["pass"])
        self.assertEqual(r["components"],2)
        self.assertEqual([c["signed_volume"] for c in r["component_reports"]], [1,1])
        self.assertFalse(inspect_mesh(m, expected_components=1)["pass"])

    def test_attributes(self):
        m = cube()
        # Per-vertex attributes for structural preservation only; not shading correctness.
        m["normals"] = [[0,0,1]] * 8
        m["uvs"] = [[i/8, 0.25] for i in range(8)]
        m["material_groups"] = [{"material":"base", "start_face":0, "face_count":2},
                                {"material":"steel", "start_face":2, "face_count":10}]
        a = inspect_mesh(m)
        self.assertTrue(a["pass"])
        n = copy.deepcopy(m)
        n["uvs"][0] = [0.9,0.2]
        n.pop("material_groups")
        n["face_materials"] = ["base"] * 2 + ["steel"] * 10
        self.assertEqual(verify_preserved(a, inspect_mesh(n))["changed_or_removed"], ["uvs_sha256"])
        n["face_materials"][0] = "other"
        self.assertEqual(len(verify_preserved(a, inspect_mesh(n))["changed_or_removed"]), 2)
        n["normals"][0] = [0,0,0]
        self.assertFalse(inspect_mesh(n)["pass"])
        bad = copy.deepcopy(m)
        bad["material_groups"][1]["start_face"] = 1
        with self.assertRaises(DescriptorError):
            inspect_mesh(bad)

    def test_invalid_input(self):
        for payload in ('{"vertices":NaN}', '{"triangles":[],"triangles":[]}', '[]', 'a/b.json'):
            with self.assertRaises(DescriptorError):
                load_descriptor(payload)
        m = cube()
        m["vertices"][0] = [float("inf"),0,0]
        with self.assertRaises(DescriptorError):
            inspect_mesh(m)
        m = cube()
        m["triangles"][0][1] = True
        self.assertFalse(inspect_mesh(m)["pass"])

    def test_translated_fixture_measurement(self):
        m = join(cube(3*x,3*y,3*z) for x in range(8) for y in range(8) for z in range(8))
        payload = json.dumps(m, separators=(",",":"))
        start = time.monotonic()
        report = inspect_mesh(load_descriptor(payload), expected_components=512, require_outward=True)
        elapsed = time.monotonic() - start
        self.assertTrue(report["pass"])
        self.assertEqual((report["vertices"],report["triangles"],report["components"]),(4096,6144,512))
        self.assertTrue(report["component_reports_truncated"])
        p = Path(__file__).with_name("benchmark.json")
        p.write_text(json.dumps({"scope":"synthetic CPU-only Python mesh preflight fixture",
                                 "seconds":elapsed,"vertices":4096,"triangles":6144,"components":512,
                                 "descriptor_bytes":len(payload),"pass":True},indent=2)+"\n")


if __name__ == "__main__":
    unittest.main()

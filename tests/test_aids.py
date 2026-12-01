"""Tests for aids.py. They need no OpenSCAD."""
import glob
import json
import math
import os
import struct
import tempfile
import unittest

import aids

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def make(aid, **over):
    """Default parameter set of an aid with some values changed."""
    p = {"aid": aid}
    p.update(aids.defaults(aid))
    p.update(over)
    return p


def ids(errors):
    return [e.split(":")[0] for e in errors]


def sample(rule):
    paths = glob.glob(os.path.join(ROOT, "samples", "invalid", f"{rule}_*.json"))
    assert len(paths) == 1, f"expected one sample for {rule}"
    with open(paths[0], encoding="utf-8") as f:
        return json.load(f)


def cube_triangles(size=10.0):
    """Twelve triangles of a cube from the origin, outward normals (counter-clockwise)."""
    s = size
    v = [(0, 0, 0), (s, 0, 0), (s, s, 0), (0, s, 0), (0, 0, s), (s, 0, s), (s, s, s), (0, s, s)]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (0, 4, 7, 3)]
    tris = []
    for a, b, c, d in faces:
        tris.append((v[a], v[b], v[c]))
        tris.append((v[a], v[c], v[d]))
    return tris


def write_ascii_stl(path, tris):
    with open(path, "w") as f:
        f.write("solid t\n")
        for t in tris:
            f.write("facet normal 0 0 0\n outer loop\n")
            for x, y, z in t:
                f.write(f"  vertex {x} {y} {z}\n")
            f.write(" endloop\nendfacet\n")
        f.write("endsolid t\n")


def write_binary_stl(path, tris):
    with open(path, "wb") as f:
        f.write(b"binary".ljust(80, b" "))
        f.write(struct.pack("<I", len(tris)))
        for t in tris:
            f.write(struct.pack("<12fH", 0, 0, 0, *t[0], *t[1], *t[2], 0))


class ValidationTests(unittest.TestCase):
    def test_aid001_unknown_aid(self):
        self.assertEqual(ids(aids.validate({"aid": "spoon"})), ["AID001"])

    def test_aid001_missing_aid(self):
        self.assertEqual(ids(aids.validate({"key_bow_width": 25})), ["AID001"])

    def test_aid001_key_of_another_aid(self):
        errors = aids.validate(make("key_turner", loop_width=12))
        self.assertEqual(ids(errors), ["AID001"])
        self.assertIn("loop_width", errors[0])

    def test_aid002_missing_key(self):
        p = make("pen_grip")
        del p["grip_length"]
        errors = aids.validate(p)
        self.assertEqual(ids(errors), ["AID002"])
        self.assertIn("grip_length", errors[0])

    def test_aid003_not_a_number(self):
        self.assertEqual(ids(aids.validate(make("key_turner", key_bow_width="25"))), ["AID003"])

    def test_aid003_not_whole(self):
        self.assertEqual(ids(aids.validate(make("jar_opener", step_count=3.5))), ["AID003"])
        self.assertEqual(ids(aids.validate(make("jar_opener", rib_count=11.5))), ["AID003"])

    def test_aid004_out_of_range(self):
        self.assertEqual(ids(aids.validate(make("key_turner", key_bow_width=40))), ["AID004"])
        self.assertEqual(ids(aids.validate(make("pen_grip", fit_allowance=-0.4))), ["AID004"])

    def test_aid004_range_edges_pass(self):
        self.assertEqual(aids.validate(make("key_turner", key_bow_width=15)), [])
        self.assertEqual(aids.validate(make("pen_grip", fit_allowance=0.5, grip_diameter=35)), [])

    def test_aid005_choice_not_allowed(self):
        self.assertEqual(ids(aids.validate(make("pen_grip", finger_dimples=2))), ["AID005"])
        self.assertEqual(ids(aids.validate(make("key_turner", screw_hole="yes"))), ["AID005"])
        self.assertEqual(ids(aids.validate(make("pen_grip", split=1))), ["AID005"])

    def test_cross_checks_wait_for_range_checks(self):
        # key_bow_width is out of range; the AID010 defect is also present but must not show.
        p = make("key_turner", key_bow_width=40, handle_thickness=10,
                 key_bow_thickness=4.0, slot_clearance=0.5)
        self.assertEqual(ids(aids.validate(p)), ["AID004"])

    def test_every_invalid_sample_gives_only_its_rule(self):
        for n in list(range(10, 19)):
            rule = f"AID0{n}"
            with self.subTest(rule=rule):
                self.assertEqual(ids(aids.validate(sample(rule))), [rule])

    def test_aid010(self):
        self.assertEqual(ids(aids.validate(sample("AID010"))), ["AID010"])

    def test_aid011(self):
        self.assertEqual(ids(aids.validate(sample("AID011"))), ["AID011"])

    def test_aid012(self):
        self.assertEqual(ids(aids.validate(sample("AID012"))), ["AID012"])

    def test_aid013(self):
        self.assertEqual(ids(aids.validate(sample("AID013"))), ["AID013"])

    def test_aid014(self):
        self.assertEqual(ids(aids.validate(sample("AID014"))), ["AID014"])

    def test_aid015(self):
        self.assertEqual(ids(aids.validate(sample("AID015"))), ["AID015"])

    def test_aid016(self):
        self.assertEqual(ids(aids.validate(sample("AID016"))), ["AID016"])

    def test_aid017(self):
        self.assertEqual(ids(aids.validate(sample("AID017"))), ["AID017"])

    def test_aid018_stub_handle_only(self):
        self.assertEqual(ids(aids.validate(sample("AID018"))), ["AID018"])
        self.assertEqual(aids.validate(make("jar_opener", handle_length=0)), [])
        self.assertEqual(aids.validate(make("jar_opener", handle_length=40)), [])

    def test_every_preset_is_valid(self):
        for name in aids.PRESETS:
            with self.subTest(preset=name):
                self.assertEqual(aids.validate(aids.preset_params(name)), [])

    def test_bool_rejected_for_numbers(self):
        self.assertEqual(ids(aids.validate(make("key_turner", key_bow_width=True))), ["AID003"])
        self.assertEqual(ids(aids.validate(make("jar_opener", step_count=True))), ["AID003"])
        self.assertEqual(ids(aids.validate(make("pen_grip", finger_dimples=False))), ["AID003"])

    def test_example_file_is_valid(self):
        with open(os.path.join(ROOT, "samples", "my_key.json"), encoding="utf-8") as f:
            self.assertEqual(aids.validate(json.load(f)), [])

    def test_boundary_aid010_is_valid_at_exactly_6(self):
        # handle 10 - (3.5 + 2 * 0.25) = 6.0 mm: allowed.
        p = make("key_turner", handle_thickness=10, key_bow_thickness=3.5)
        self.assertEqual(aids.validate(p), [])


class GeometryTests(unittest.TestCase):
    def test_key_slot_size(self):
        slot = aids.slot_size(aids.preset_params("KEY-M"))
        self.assertEqual(tuple(round(v, 6) for v in slot), (25.5, 2.9, 18))

    def test_key_bbox(self):
        self.assertEqual(aids.expected_size("key_turner", aids.preset_params("KEY-M")), (41, 80, 16))
        self.assertEqual(aids.expected_size("key_turner", aids.preset_params("KEY-L")), (49, 110, 16))

    def test_hook_opening(self):
        self.assertEqual(aids.hook_opening(aids.preset_params("HOOK-M")), 6.0)

    def test_hook_bbox(self):
        self.assertEqual(aids.expected_size("button_hook", aids.preset_params("HOOK-M")), (25, 135, 25))
        # A loop wider than the handle sets the X size.
        p = make("button_hook", handle_diameter=15, loop_width=20)
        self.assertEqual(aids.expected_size("button_hook", p)[0], 20)

    def test_jar_steps_n2(self):
        p = make("jar_opener", step_count=2, lid_min=40, lid_max=90)
        self.assertEqual(aids.jar_steps(p), [90, 40])

    def test_jar_steps_n6(self):
        p = make("jar_opener", step_count=6, lid_min=40, lid_max=90)
        self.assertEqual(aids.jar_steps(p), [90, 80, 70, 60, 50, 40])

    def test_jar_steps_default(self):
        self.assertEqual(aids.jar_steps(aids.preset_params("JAR-M")), [90, 75, 60, 45])

    def test_jar_bbox_with_handle(self):
        # radius 45 + 4 = 49; height 4 * 8 + 4 = 36; X = 98 + 100.
        self.assertEqual(aids.expected_size("jar_opener", aids.preset_params("JAR-M")), (198, 98, 36))

    def test_jar_bbox_without_handle(self):
        self.assertEqual(aids.expected_size("jar_opener", aids.preset_params("JAR-NOHANDLE")),
                         (98, 98, 36))

    def test_pen_bore(self):
        self.assertAlmostEqual(aids.pen_bore(aids.preset_params("PEN-M")), 9.2)
        self.assertAlmostEqual(aids.pen_bore(make("pen_grip", fit_allowance=-0.3)), 8.7)

    def test_pen_bbox(self):
        x, y, z = aids.expected_size("pen_grip", aids.preset_params("PEN-M"))
        self.assertAlmostEqual(x, 24 * (math.cos(math.radians(30)) + 1) / 2, places=6)
        self.assertAlmostEqual(y, 21.0, places=6)
        self.assertEqual(z, 40)

    def test_pen_wall_factor(self):
        self.assertEqual(aids.PEN_FLAT_FACTOR, 0.75)
        # (12 - 4.6) * 0.75 = 5.55
        self.assertAlmostEqual(aids.pen_wall(aids.preset_params("PEN-M")), 5.55)

    def test_summary_lines(self):
        self.assertEqual(aids.summary("key_turner", aids.preset_params("KEY-M")),
                         "41.0 x 80.0 x 16.0 mm, slot 25.5 x 2.9 x 18.0 mm")
        self.assertIn("loop opening 6.0 mm", aids.summary("button_hook", aids.preset_params("HOOK-M")))
        self.assertIn("bore 9.2 mm", aids.summary("pen_grip", aids.preset_params("PEN-M")))


class FileTests(unittest.TestCase):
    def test_preset_file_per_aid(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(aids.write_presets(tmp), [])
            for aid in aids.AIDS:
                path = os.path.join(tmp, "presets", f"{aid}_presets.json")
                self.assertTrue(os.path.exists(path), path)
                with open(path, encoding="utf-8") as f:
                    data = json.load(f)
                self.assertEqual(data["fileFormatVersion"], "1")
                want = [n for n, (a, _o) in aids.PRESETS.items() if a == aid]
                self.assertEqual(sorted(data["parameterSets"]), sorted(want))
                self.assertEqual(len(want), 2)

    def test_values_are_strings(self):
        sets = aids.preset_sets("key_turner")["parameterSets"]
        self.assertEqual(sets["KEY-M"]["key_bow_thickness"], "2.4")
        self.assertEqual(sets["KEY-M"]["screw_hole"], "true")
        self.assertEqual(sets["KEY-L"]["handle_length"], "110")
        for aid in aids.AIDS:
            for values in aids.preset_sets(aid)["parameterSets"].values():
                self.assertEqual(sorted(values), sorted(n for n, *_ in aids.PARAMS[aid]))
                self.assertTrue(all(isinstance(v, str) for v in values.values()))
        pen = aids.preset_sets("pen_grip")["parameterSets"]["PEN-THICK"]
        self.assertEqual(pen["split"], "false")

    def test_committed_preset_files_match_code(self):
        for aid in aids.AIDS:
            with open(os.path.join(ROOT, "presets", f"{aid}_presets.json"), encoding="utf-8") as f:
                self.assertEqual(json.load(f), aids.preset_sets(aid))

    def test_render_command_shape(self):
        cmd = aids.render_cmd("openscad", "KEY-M", "stl")
        self.assertEqual(cmd[0], "openscad")
        self.assertEqual(cmd[cmd.index("-p") + 1], "presets/key_turner_presets.json")
        self.assertEqual(cmd[cmd.index("-P") + 1], "KEY-M")
        self.assertEqual(cmd[cmd.index("-o") + 1], "out/KEY-M.stl")
        self.assertEqual(cmd[-1], "key_turner.scad")
        png = aids.render_cmd("openscad", "PEN-M", "png")
        self.assertEqual(png[png.index("-o") + 1], "out/PEN-M_iso.png")
        self.assertEqual(png[-1], "pen_grip.scad")
        self.assertTrue(any(a.startswith("--camera=") for a in png))

    def test_card_text_has_every_field(self):
        for name in aids.PRESETS:
            with self.subTest(preset=name):
                with tempfile.TemporaryDirectory() as tmp:
                    text = aids.card_text(name, tmp)
                aid = aids.PRESETS[name][0]
                for label in ("Aid:", "Key sizes:", "Expected size:", "Mass (PLA):", "Print notes:"):
                    self.assertIn(label, text)
                self.assertIn(aid, text)
                for key, *_ in aids.PARAMS[aid]:
                    self.assertIn(key, text)
                self.assertIn(aids.size_text(aids.expected_size(aid, aids.preset_params(name))), text)
                self.assertIn("Not a medical device", text)

    def test_card_uses_stl_mass_when_present(self):
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, "out"))
            write_ascii_stl(os.path.join(tmp, "out", "KEY-M.stl"), cube_triangles(100.0))
            text = aids.card_text("KEY-M", tmp)
        # 100 mm cube = 1000 cm3 = 1240 g
        self.assertIn("1240 g", text)

    def test_cli_exit_codes(self):
        self.assertEqual(aids.main(["card", "KEY-M"]), 0)
        self.assertEqual(aids.main(["card", "NOPE"]), 2)
        self.assertEqual(aids.main(["check", os.path.join(ROOT, "samples", "my_key.json")]), 0)
        bad = glob.glob(os.path.join(ROOT, "samples", "invalid", "AID010_*.json"))[0]
        self.assertEqual(aids.main(["check", bad]), 1)
        self.assertEqual(aids.main(["check", os.path.join(ROOT, "no_such_file.json")]), 2)
        self.assertEqual(aids.main(["render", "--only", "NOPE"]), 2)
        with self.assertRaises(SystemExit) as ctx:
            aids.main(["unknown"])
        self.assertEqual(ctx.exception.code, 2)


class StlTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def path(self, name):
        return os.path.join(self.tmp.name, name)

    def test_read_ascii(self):
        write_ascii_stl(self.path("a.stl"), cube_triangles())
        tris = aids.read_stl(self.path("a.stl"))
        self.assertEqual(len(tris), 12)
        self.assertEqual(aids.stl_size(tris), (10, 10, 10))

    def test_read_binary(self):
        write_binary_stl(self.path("b.stl"), cube_triangles())
        tris = aids.read_stl(self.path("b.stl"))
        self.assertEqual(len(tris), 12)
        self.assertEqual(aids.stl_size(tris), (10, 10, 10))

    def test_bbox_check_pass_and_fail(self):
        write_ascii_stl(self.path("c.stl"), cube_triangles())
        problems, info = aids.check_stl(self.path("c.stl"), (10.3, 9.8, 10))
        self.assertEqual(problems, [])
        self.assertEqual(info["triangles"], 12)
        problems, _info = aids.check_stl(self.path("c.stl"), (10, 11, 10))
        self.assertEqual(len(problems), 1)
        self.assertIn("Y size", problems[0])

    def test_volume_of_cube(self):
        self.assertAlmostEqual(aids.stl_volume(cube_triangles(10.0)), 1000.0)

    def test_volume_same_for_binary_and_inverted(self):
        inverted = [(a, c, b) for a, b, c in cube_triangles(10.0)]
        self.assertAlmostEqual(aids.stl_volume(inverted), 1000.0)

    def test_empty_stl_fails(self):
        with open(self.path("e.stl"), "w") as f:
            f.write("solid empty\nendsolid empty\n")
        problems, _info = aids.check_stl(self.path("e.stl"), (1, 1, 1))
        self.assertEqual(problems, ["STL has no triangles"])

    def test_png_check(self):
        good = self.path("g.png")
        with open(good, "wb") as f:
            f.write(aids.PNG_SIGNATURE + b"x" * 3000)
        self.assertEqual(aids.check_png(good), [])
        small = self.path("s.png")
        with open(small, "wb") as f:
            f.write(aids.PNG_SIGNATURE + b"x")
        self.assertEqual(len(aids.check_png(small)), 1)
        wrong = self.path("w.png")
        with open(wrong, "wb") as f:
            f.write(b"x" * 3000)
        self.assertEqual(len(aids.check_png(wrong)), 1)

    def test_mass(self):
        self.assertAlmostEqual(aids.mass_g(48.1), 59.644)


if __name__ == "__main__":
    unittest.main()

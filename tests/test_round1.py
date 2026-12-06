"""Tests for round 1: --strict (AID019, AID020), card material and infill, check --format json."""
import json
import os
import tempfile
import unittest

import aids
from tests.helpers2 import cube_ascii_stl, extra_path, ids, load_extra, make, run

AID010_FILE = os.path.join(aids.ROOT, "samples", "invalid", "AID010_key_turner_thin_slot_wall.json")
MY_KEY = os.path.join(aids.ROOT, "samples", "my_key.json")


class PenFlatWallTests(unittest.TestCase):
    """1.1 AID019: exact flat-side wall."""

    def test_formula_by_hand_pen_m(self):
        # 0.375 * 24 - 9.2 / 2 = 9.0 - 4.6 = 4.4
        self.assertAlmostEqual(aids.pen_flat_wall(aids.preset_params("PEN-M")), 4.4)

    def test_planted_set_fires_only_with_flag(self):
        p = load_extra("AID019_pen_flat_wall.json")
        self.assertEqual(aids.validate(p), [])
        self.assertEqual(ids(aids.all_errors(p, strict=True)), ["AID019"])
        code, out = run(["check", extra_path("AID019_pen_flat_wall.json"), "--strict"])
        self.assertEqual(code, 1)
        self.assertTrue(out.startswith("AID019:"))

    def test_all_presets_pass_with_flag(self):
        for name in aids.PRESETS:
            with self.subTest(preset=name):
                self.assertEqual(aids.all_errors(aids.preset_params(name), strict=True), [])
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(aids.write_presets(tmp, strict=True), [])

    def test_output_without_flag_is_unchanged(self):
        code, out = run(["check", extra_path("AID019_pen_flat_wall.json")])
        self.assertEqual(code, 0)
        self.assertEqual(out, "OK\n  aid: pen_grip\n  expected size: 14.0 x 13.1 x 40.0 mm\n"
                              "  bore: 9.5 mm, flat-side wall estimate: 2.06 mm\n")
        code, out = run(["check", MY_KEY])
        self.assertEqual(code, 0)
        self.assertNotIn("strict", out)


class PenDimpleWallTests(unittest.TestCase):
    """1.2 AID020: wall under a finger dimple."""

    def test_value_by_hand(self):
        # 24 / 2 - 9.2 / 2 - 2 = 12 - 4.6 - 2 = 5.4
        self.assertAlmostEqual(aids.pen_dimple_wall(aids.preset_params("PEN-M")), 5.4)
        p = load_extra("AID020_pen_dimple_wall.json")
        self.assertAlmostEqual(aids.pen_flat_wall(p), 2.025)
        self.assertAlmostEqual(aids.pen_dimple_wall(p), 1.9)

    def test_planted_set_gives_only_aid020(self):
        p = load_extra("AID020_pen_dimple_wall.json")
        self.assertEqual(aids.validate(p), [])
        self.assertEqual(ids(aids.all_errors(p, strict=True)), ["AID020"])

    def test_silent_without_dimples(self):
        p = load_extra("AID020_pen_dimple_wall.json")
        p["finger_dimples"] = 0
        self.assertEqual(aids.all_errors(p, strict=True), [])


class CardMaterialTests(unittest.TestCase):
    """1.3 material, infill, and shell fraction on the card."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        os.makedirs(os.path.join(self.tmp.name, "out"))
        # 100 mm cube = 1000 cm3
        cube_ascii_stl(os.path.join(self.tmp.name, "out", "KEY-M.stl"), 100.0)

    def test_default_card_unchanged(self):
        text = aids.card_text("KEY-M", self.tmp.name)
        self.assertIn("\nMass (PLA):    1240 g solid, from out/KEY-M.stl\n", text)
        self.assertEqual(text, aids.card_text("KEY-M", self.tmp.name, "PLA", 100, 0.5))
        # Shell fraction alone has no effect at 100 percent infill.
        self.assertEqual(text, aids.card_text("KEY-M", self.tmp.name, "PLA", 100, 0.2))

    def test_zero_infill_equals_shell_share(self):
        self.assertAlmostEqual(aids.print_mass_g(1000, "PLA", 0, 0.5), 620.0)
        text = aids.card_text("KEY-M", self.tmp.name, "PLA", 0, 0.5)
        self.assertIn("Mass (PLA):    620 g PLA, 0 percent infill, shell fraction 0.5", text)

    def test_petg_case(self):
        # 1.27 * 1000 * (0.5 + 0.5 * 0.2) = 762
        self.assertAlmostEqual(aids.print_mass_g(1000, "PETG", 20, 0.5), 762.0)
        text = aids.card_text("KEY-M", self.tmp.name, "PETG", 20, 0.5)
        self.assertIn("Mass (PETG):   762 g PETG, 20 percent infill, shell fraction 0.5", text)

    def test_bad_values_exit_2(self):
        self.assertEqual(run(["card", "KEY-M", "--infill", "101"])[0], 2)
        self.assertEqual(run(["card", "KEY-M", "--infill", "-1"])[0], 2)
        self.assertEqual(run(["card", "KEY-M", "--infill", "nan"])[0], 2)
        self.assertEqual(run(["card", "KEY-M", "--shell-fraction", "1.5"])[0], 2)
        with self.assertRaises(SystemExit) as ctx:
            run(["card", "KEY-M", "--material", "WOOD"])
        self.assertEqual(ctx.exception.code, 2)

    def test_no_stl_mass_not_known(self):
        with tempfile.TemporaryDirectory() as empty:
            text = aids.card_text("KEY-M", empty, "TPU", 15, 0.4)
        self.assertIn("Mass (TPU):    not known until the part is rendered", text)
        self.assertIn("TPU, 15 percent infill, shell fraction 0.4", text)


class CheckJsonTests(unittest.TestCase):
    """1.4 check --format json."""

    def test_valid_file(self):
        code, out = run(["check", MY_KEY, "--format", "json"])
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(sorted(data), ["aid", "derived", "errors", "ok"])
        self.assertEqual(list(data), sorted(data))
        self.assertEqual(data["aid"], "key_turner")
        self.assertTrue(data["ok"])
        self.assertEqual(data["errors"], [])
        self.assertEqual(data["derived"]["expected_size"], [40.0, 90.0, 16.0])
        self.assertEqual(data["derived"]["slot"], [24.5, 2.7, 16.0])

    def test_invalid_file_exit_1(self):
        code, out = run(["check", AID010_FILE, "--format", "json"])
        self.assertEqual(code, 1)
        data = json.loads(out)
        self.assertFalse(data["ok"])
        self.assertEqual(ids(data["errors"]), ["AID010"])
        self.assertEqual(data["derived"], {})
        # Strict findings go in errors too.
        code, out = run(["check", extra_path("AID019_pen_flat_wall.json"), "--strict", "--format", "json"])
        self.assertEqual(code, 1)
        self.assertEqual(ids(json.loads(out)["errors"]), ["AID019"])

    def test_text_output_unchanged(self):
        self.assertEqual(run(["check", MY_KEY]), run(["check", MY_KEY, "--format", "text"]))
        code, out = run(["check", AID010_FILE])
        self.assertEqual(code, 1)
        self.assertEqual(out, "AID010: slot walls are under 3 mm (handle_thickness minus slot "
                              "thickness is 5.00 mm, needs 6)\n")


if __name__ == "__main__":
    unittest.main()

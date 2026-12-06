"""Daily living aids: validate measurements, write OpenSCAD presets, render, check STL, print cards.

Standard library only. Sub-commands: check, presets, render, card.
Flag --strict (check, presets) adds the rules AID019 and up.
Exit codes: 0 OK, 1 validation or render check failed, 2 usage error, unknown aid or preset.
"""
import argparse
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys

BANNER = ("Daily living aids. Not a medical device. "
          "Check every aid with the user before regular use.")
ROOT = os.path.dirname(os.path.abspath(__file__))
PRESET_DIR = "presets"
OUT_DIR = "out"
PLA_G_PER_CM3 = 1.24   # density used for the mass estimate (solid part)
TOLERANCE = 0.5        # mm, bounding box tolerance
PEN_FLAT_FACTOR = 0.75  # flat-side factor of the pen grip hull (design constant)
PNG_MIN_BYTES = 2000
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"

# Fixed design constants (mm), shared with the .scad files.
KEY_MARGIN = 8
KEY_WALL_MIN = 3.0
HOOK_OPENING_MIN = 4
JAR_RIB_HEIGHT = 1.5
JAR_BAR_WIDTH = 25
JAR_BAR_THICKNESS = 12
JAR_STUB_LIMIT = 40
PEN_WALL_MIN = 2.0
PEN_SPLIT_MIN_PEN = 7
PEN_DIMPLE_DEPTH = 2

# Densities (g/cm3) for the card mass. PLA stays the default.
DENSITY = {"PLA": PLA_G_PER_CM3, "PETG": 1.27, "TPU": 1.21}

FLOAT, INT, BOOL, CHOICE = "float", "int", "bool", "choice"

# aid -> list of (name, kind, range or choices, default)
PARAMS = {
    "key_turner": [
        ("key_bow_width", FLOAT, (15, 35), 25),
        ("key_bow_thickness", FLOAT, (1.5, 4.0), 2.4),
        ("key_bow_depth", FLOAT, (10, 30), 18),
        ("slot_clearance", FLOAT, (0.1, 0.5), 0.25),
        ("handle_length", FLOAT, (50, 120), 80),
        ("handle_thickness", FLOAT, (10, 25), 16),
        ("screw_hole", BOOL, None, True),
    ],
    "button_hook": [
        ("handle_diameter", FLOAT, (15, 40), 25),
        ("handle_length", FLOAT, (60, 140), 100),
        ("loop_width", FLOAT, (8, 20), 12),
        ("loop_length", FLOAT, (20, 50), 35),
        ("loop_thickness", FLOAT, (2.5, 5.0), 3.0),
    ],
    "jar_opener": [
        ("lid_min", FLOAT, (30, 100), 45),
        ("lid_max", FLOAT, (50, 130), 90),
        ("step_count", INT, (2, 6), 4),
        ("step_height", FLOAT, (6, 15), 8),
        ("rib_count", INT, (0, 24), 12),
        ("handle_length", FLOAT, (0, 150), 100),
        ("wall", FLOAT, (3, 6), 4),
    ],
    "pen_grip": [
        ("pen_diameter", FLOAT, (6, 14), 9),
        ("grip_diameter", FLOAT, (15, 35), 24),
        ("grip_length", FLOAT, (25, 60), 40),
        ("finger_dimples", CHOICE, (0, 3), 3),
        ("split", BOOL, None, True),
        ("fit_allowance", FLOAT, (-0.3, 0.5), 0.2),
    ],
}
AIDS = list(PARAMS)

# preset name -> (aid, overrides of the defaults)
PRESETS = {
    "KEY-M": ("key_turner", {}),
    "KEY-L": ("key_turner", {"key_bow_width": 33, "key_bow_thickness": 3.5,
                             "handle_length": 110}),
    "HOOK-M": ("button_hook", {}),
    "HOOK-L": ("button_hook", {"handle_diameter": 35, "handle_length": 130}),
    "JAR-M": ("jar_opener", {}),
    "JAR-NOHANDLE": ("jar_opener", {"handle_length": 0}),
    "PEN-M": ("pen_grip", {}),
    "PEN-THICK": ("pen_grip", {"pen_diameter": 12, "grip_diameter": 32, "split": False}),
}

PRINT_NOTES = {
    "key_turner": [
        "Stand the paddle on its closed end so the slot points up. This needs no supports.",
        "Suggested start: 0.2 mm layers, 4 perimeters, 30 percent infill. Adjust for your printer.",
        "Test the key in the slot before use. Print a larger slot_clearance if it is tight.",
    ],
    "button_hook": [
        "Lay the handle on its side and add support under the loop, or print with a brim.",
        "Suggested start: 0.2 mm layers, 4 perimeters, 30 percent infill. Adjust for your printer.",
        "Check the loop for burrs and sand them off before use.",
    ],
    "jar_opener": [
        "Print with the floor on the bed and the pocket facing up. This needs no supports.",
        "Suggested start: 0.2 mm layers, 4 perimeters, 30 percent infill. Adjust for your printer.",
        "A lid fits a step when its diameter is 3 mm under the step diameter, up to the step diameter.",
    ],
    "pen_grip": [
        "Print upright with the axis vertical. This needs no supports.",
        "Suggested start: 0.15 mm layers, 3 perimeters, 20 percent infill. Adjust for your printer.",
        "Test the pen in the bore. Change fit_allowance by 0.1 mm steps if it is loose or tight.",
    ],
}


# ---------------------------------------------------------------- validation

def is_number(v):
    """True for a finite int or float. A bool is not a number."""
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def less(a, b):
    """a < b with a small rounding guard against float noise."""
    return round(a - b, 9) < 0


def range_errors(aid, data):
    """Checks AID001..AID005 on one parameter set."""
    errors = []
    names = [spec[0] for spec in PARAMS[aid]]
    for key in data:
        if key != "aid" and key not in names:
            errors.append(f"AID001: unknown key '{key}' for {aid}")
    for name, kind, rng, _default in PARAMS[aid]:
        if name not in data:
            errors.append(f"AID002: missing key '{name}'")
            continue
        v = data[name]
        if kind == BOOL:
            if not isinstance(v, bool):
                errors.append(f"AID005: {name} must be true or false, got {v!r}")
        elif not is_number(v):
            errors.append(f"AID003: {name} must be a number, got {v!r}")
        elif kind == CHOICE:
            if v not in rng:
                errors.append(f"AID005: {name} must be one of {list(rng)}, got {v!r}")
        elif kind == INT and v != int(v):
            errors.append(f"AID003: {name} must be a whole number, got {v!r}")
        elif not rng[0] <= v <= rng[1]:
            errors.append(f"AID004: {name} {v} is out of range {rng[0]}..{rng[1]}")
    return errors


def cross_errors(aid, p):
    """Checks AID010..AID018. Call only when all range checks pass."""
    errors = []
    if aid == "key_turner":
        wall = p["handle_thickness"] - (p["key_bow_thickness"] + 2 * p["slot_clearance"])
        if less(wall, 2 * KEY_WALL_MIN):
            errors.append(f"AID010: slot walls are under {KEY_WALL_MIN:g} mm "
                          f"(handle_thickness minus slot thickness is {wall:.2f} mm, needs {2 * KEY_WALL_MIN:g})")
        if p["key_bow_depth"] > p["handle_length"] - 30:
            errors.append("AID011: key_bow_depth is more than handle_length minus 30 "
                          "(too little handle left)")
    elif aid == "button_hook":
        opening = hook_opening(p)
        if less(opening, HOOK_OPENING_MIN):
            errors.append(f"AID012: loop opening is {opening:g} mm, under {HOOK_OPENING_MIN} mm "
                          "(too small for a button thread)")
        if less(p["loop_length"], 2 * p["loop_width"]):
            errors.append("AID013: loop_length is under 2 times loop_width")
    elif aid == "jar_opener":
        if p["lid_max"] <= p["lid_min"] + 10:
            errors.append("AID014: lid_max must be more than lid_min + 10")
        drop = (p["lid_max"] - p["lid_min"]) / (p["step_count"] - 1)
        if less(drop, 6):
            errors.append(f"AID015: step drop is {drop:.2f} mm, under 6 mm "
                          "(steps too small to tell apart)")
        if 0 < p["handle_length"] < JAR_STUB_LIMIT:
            errors.append("AID018: a handle shorter than 40 mm gives no lever; use 0 or 40 or more")
    elif aid == "pen_grip":
        wall = pen_wall(p)
        if less(wall, PEN_WALL_MIN):
            errors.append(f"AID016: wall at the flat side is {wall:.2f} mm, under 2.0 mm")
        if p["split"] and p["pen_diameter"] < PEN_SPLIT_MIN_PEN:
            errors.append("AID017: split with pen_diameter under 7 mm cuts too much of a thin bore")
    return errors


def validate(data):
    """Return a list of 'AIDxxx: message' lines. An empty list means the set is valid."""
    aid = data.get("aid") if isinstance(data, dict) else None
    if not isinstance(aid, str) or aid not in PARAMS:
        return [f"AID001: unknown or missing aid {aid!r}; use one of {', '.join(AIDS)}"]
    errors = range_errors(aid, data)
    if not errors:
        errors = cross_errors(aid, data)
    return errors


def extra_checks(aid, p):
    """Strict checks AID019 and up (flag --strict). Return [] when the range checks fail."""
    if aid not in PARAMS or not isinstance(p, dict) or range_errors(aid, p):
        return []
    errors = []
    if aid == "pen_grip":
        flat = pen_flat_wall(p)
        if less(flat, PEN_WALL_MIN):
            errors.append(f"AID019: exact flat-side wall is {flat:.3f} mm, under {PEN_WALL_MIN} mm")
        dimple = pen_dimple_wall(p)
        if p["finger_dimples"] == 3 and less(dimple, PEN_WALL_MIN):
            errors.append(f"AID020: wall under a finger dimple is {dimple:.3f} mm, under {PEN_WALL_MIN} mm")
    return errors


def all_errors(data, strict=False):
    """validate() plus extra_checks() when strict is set."""
    errors = validate(data)
    if strict and isinstance(data, dict):
        errors += extra_checks(data.get("aid"), data)
    return errors


# ---------------------------------------------------------------- geometry

def defaults(aid):
    return {name: default for name, _k, _r, default in PARAMS[aid]}


def preset_params(name):
    """Full parameter set of a preset, including the aid name."""
    aid, overrides = PRESETS[name]
    p = {"aid": aid}
    p.update(defaults(aid))
    p.update(overrides)
    return p


def slot_size(p):
    c = p["slot_clearance"]
    return (p["key_bow_width"] + 2 * c, p["key_bow_thickness"] + 2 * c, p["key_bow_depth"])


def hook_opening(p):
    return p["loop_width"] - 2 * p["loop_thickness"]


def jar_steps(p):
    """Inner diameters of the steps, largest first (at the open face)."""
    n = int(p["step_count"])
    drop = (p["lid_max"] - p["lid_min"]) / (n - 1)
    return [p["lid_max"] - i * drop for i in range(n)]


def jar_radius(p):
    return p["lid_max"] / 2 + p["wall"]


def jar_height(p):
    return p["step_count"] * p["step_height"] + p["wall"]


def pen_bore(p):
    return p["pen_diameter"] + p["fit_allowance"]


def pen_wall(p):
    """Wall at the flat side. The 0.75 factor is a design constant of the hull shape."""
    return (p["grip_diameter"] / 2 - pen_bore(p) / 2) * PEN_FLAT_FACTOR


def pen_flat_wall(p):
    """Exact wall at a flat side: the flat sits g/8 + g/4 = 0.375 * g from the axis."""
    return 0.375 * p["grip_diameter"] - pen_bore(p) / 2


def pen_dimple_wall(p):
    """Wall under a finger dimple: corner wall minus the 2 mm dimple depth."""
    return p["grip_diameter"] / 2 - pen_bore(p) / 2 - PEN_DIMPLE_DEPTH


def expected_size(aid, p):
    """Expected bounding box size (x, y, z) in mm, from the same formulas as the .scad files."""
    if aid == "key_turner":
        return (p["key_bow_width"] + 2 * KEY_MARGIN, p["handle_length"], p["handle_thickness"])
    if aid == "button_hook":
        return (max(p["handle_diameter"], p["loop_width"]),
                p["handle_length"] + p["loop_length"],
                max(p["handle_diameter"], p["loop_thickness"]))
    if aid == "jar_opener":
        r = jar_radius(p)
        return (2 * r + p["handle_length"], 2 * r,
                max(jar_height(p), JAR_BAR_THICKNESS if p["handle_length"] > 0 else 0))
    if aid == "pen_grip":
        g = p["grip_diameter"]
        ring = g / 4   # corner circles of radius g / 4 on a circle of radius g / 4
        width = 2 * (ring * math.cos(math.radians(30)) + ring)
        height = (ring + ring) + (ring / 2 + ring)
        return (width, height, p["grip_length"])
    raise ValueError(f"unknown aid {aid}")


def size_text(size):
    return " x ".join(f"{v:.1f}" for v in size) + " mm"


def summary(aid, p):
    """One line of derived values for an aid."""
    text = size_text(expected_size(aid, p))
    if aid == "key_turner":
        return f"{text}, slot {size_text(slot_size(p))}"
    if aid == "button_hook":
        return f"{text}, loop opening {hook_opening(p):.1f} mm wide"
    if aid == "jar_opener":
        return f"{text}, steps {' / '.join(f'{d:.1f}' for d in jar_steps(p))} mm"
    return f"{text}, bore {pen_bore(p):.1f} mm"


# ---------------------------------------------------------------- preset files

def fmt_value(v):
    """OpenSCAD parameter set values are strings."""
    if isinstance(v, bool):
        return "true" if v else "false"
    return format(v, "g")


def preset_file(aid):
    return f"{PRESET_DIR}/{aid}_presets.json"


def preset_sets(aid):
    """Parameter sets of one aid in OpenSCAD set format "1"."""
    sets = {}
    for name, (a, _overrides) in PRESETS.items():
        if a == aid:
            p = preset_params(name)
            sets[name] = {k: fmt_value(p[k]) for k, *_ in PARAMS[aid]}
    return {"fileFormatVersion": "1", "parameterSets": sets}


def write_presets(root=ROOT, strict=False):
    """Validate all presets and write one file per aid. Return the list of errors."""
    errors = []
    for name in PRESETS:
        errors += [f"{name}: {e}" for e in all_errors(preset_params(name), strict)]
    if errors:
        return errors
    os.makedirs(os.path.join(root, PRESET_DIR), exist_ok=True)
    for aid in AIDS:
        path = os.path.join(root, preset_file(aid))
        with open(path, "w", newline="\n") as f:
            json.dump(preset_sets(aid), f, indent=2)
            f.write("\n")
    return []


# ---------------------------------------------------------------- STL and PNG checks

def read_stl(path):
    """Read an ASCII or binary STL. Return a list of triangles, each three (x, y, z) tuples."""
    with open(path, "rb") as f:
        data = f.read()
    if len(data) >= 84:
        count = struct.unpack_from("<I", data, 80)[0]
        if len(data) == 84 + 50 * count:
            tris = []
            for rec in struct.iter_unpack("<12fH", data[84:]):
                tris.append((rec[3:6], rec[6:9], rec[9:12]))
            return tris
    nums = re.findall(rb"vertex\s+(\S+)\s+(\S+)\s+(\S+)", data)
    pts = [(float(a), float(b), float(c)) for a, b, c in nums]
    return [tuple(pts[i:i + 3]) for i in range(0, len(pts) - 2, 3)]


def stl_size(tris):
    """Bounding box size (x, y, z) of a triangle list."""
    pts = [v for t in tris for v in t]
    return tuple(max(p[i] for p in pts) - min(p[i] for p in pts) for i in range(3))


def stl_volume(tris):
    """Volume in mm3 from signed tetrahedra. The result is positive for a closed mesh."""
    total = 0.0
    for a, b, c in tris:
        total += (a[0] * (b[1] * c[2] - b[2] * c[1])
                  - a[1] * (b[0] * c[2] - b[2] * c[0])
                  + a[2] * (b[0] * c[1] - b[1] * c[0]))
    return abs(total) / 6


def check_stl(path, expected, tol=TOLERANCE):
    """Return (problems, info). Rule 7: bounding box within tolerance and volume above zero."""
    try:
        tris = read_stl(path)
    except OSError as exc:
        return [f"cannot read {path}: {exc}"], {}
    if not tris:
        return ["STL has no triangles"], {}
    size = stl_size(tris)
    volume = stl_volume(tris)
    problems = []
    for axis, got, want in zip("XYZ", size, expected):
        if abs(got - want) > tol:
            problems.append(f"{axis} size {got:.2f} mm, expected {want:.2f} mm (tolerance {tol} mm)")
    if volume <= 0:
        problems.append("volume is not above zero")
    return problems, {"triangles": len(tris), "size": size, "volume_cm3": volume / 1000}


def check_png(path):
    """Return a list of problems with a PNG file."""
    try:
        with open(path, "rb") as f:
            data = f.read()
    except OSError as exc:
        return [f"cannot read {path}: {exc}"]
    problems = []
    if not data.startswith(PNG_SIGNATURE):
        problems.append("PNG signature is wrong")
    if len(data) <= PNG_MIN_BYTES:
        problems.append(f"PNG is only {len(data)} bytes")
    return problems


def mass_g(volume_cm3):
    return volume_cm3 * PLA_G_PER_CM3


def print_mass_g(volume_cm3, material="PLA", infill=100, shell=0.5):
    """Mass with infill: the shell share is solid, the rest is filled at infill percent."""
    return DENSITY[material] * volume_cm3 * (shell + (1 - shell) * infill / 100)


# ---------------------------------------------------------------- render

INSTALL_HELP = ("OpenSCAD was not found. Install it, then run this command again:\n"
                "  Windows: winget install OpenSCAD.OpenSCAD\n"
                "  Linux:   sudo apt-get install openscad xvfb  (then use: xvfb-run -a python aids.py render)\n"
                "  macOS:   brew install --cask openscad")


def find_openscad():
    exe = shutil.which("openscad")
    if exe:
        return exe
    for base in (os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)")):
        if base:
            cand = os.path.join(base, "OpenSCAD", "openscad.exe")
            if os.path.exists(cand):
                return cand
    return None


def render_cmd(exe, name, kind):
    """Command list for one preset. kind is 'stl' or 'png'. Run it with cwd set to the project root."""
    aid = PRESETS[name][0]
    cmd = [exe, "-p", preset_file(aid), "-P", name]
    if kind == "png":
        cmd += ["-o", f"{OUT_DIR}/{name}_iso.png", "--imgsize=800,600", "--projection=p",
                "--camera=0,0,0,60,0,30,0", "--autocenter", "--viewall"]
    else:
        cmd += ["-o", f"{OUT_DIR}/{name}.stl"]
    return cmd + [f"{aid}.scad"]


def run_openscad(cmd):
    """Run OpenSCAD. Return an error text, or None when it worked."""
    try:
        done = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=1800)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return str(exc)
    if done.returncode != 0:
        return f"OpenSCAD exit code {done.returncode}: {done.stderr.strip()[-300:]}"
    return None


def cmd_render(only=None):
    print(BANNER)
    if only is not None and only not in PRESETS:
        print(f"Unknown preset '{only}'. Presets: {', '.join(PRESETS)}", file=sys.stderr)
        return 2
    exe = find_openscad()
    if exe is None:
        print(INSTALL_HELP)
        return 0
    errors = write_presets()
    if errors:
        print("\n".join(errors))
        return 1
    os.makedirs(os.path.join(ROOT, OUT_DIR), exist_ok=True)
    failed = 0
    for name in PRESETS:
        if only is not None and name != only:
            continue
        aid = PRESETS[name][0]
        p = preset_params(name)
        problems = []
        for kind in ("stl", "png"):
            err = run_openscad(render_cmd(exe, name, kind))
            if err:
                problems.append(f"{kind} render failed: {err}")
        info = {}
        if not problems:
            stl_problems, info = check_stl(os.path.join(ROOT, OUT_DIR, f"{name}.stl"),
                                           expected_size(aid, p))
            problems += stl_problems
            problems += check_png(os.path.join(ROOT, OUT_DIR, f"{name}_iso.png"))
        if problems:
            failed += 1
            print(f"  {name}: FAILED")
            for text in problems:
                print(f"    {text}")
        else:
            print(f"  {name}: {info['triangles']} triangles, checks OK, "
                  f"volume {info['volume_cm3']:.1f} cm3, mass {mass_g(info['volume_cm3']):.0f} g (PLA)")
    return 1 if failed else 0


# ---------------------------------------------------------------- commands

def derived_values(aid, p, strict=False):
    """Derived values of a valid set, for JSON output. Numbers are rounded to 3 places."""
    def r(v):
        return round(v, 3)
    d = {"expected_size": [r(v) for v in expected_size(aid, p)]}
    if aid == "key_turner":
        d["slot"] = [r(v) for v in slot_size(p)]
    elif aid == "button_hook":
        d["loop_opening"] = r(hook_opening(p))
    elif aid == "jar_opener":
        d["step_diameters"] = [r(v) for v in jar_steps(p)]
    else:
        d["bore"] = r(pen_bore(p))
        d["flat_wall_estimate"] = r(pen_wall(p))
        if strict:
            d["flat_wall"] = r(pen_flat_wall(p))
            d["dimple_wall"] = r(pen_dimple_wall(p))
    return d


def cmd_check(path, strict=False, fmt="text"):
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as exc:
        print(f"Cannot read {path}: {exc}", file=sys.stderr)
        return 2
    errors = all_errors(data, strict)
    if fmt == "json":
        aid = data.get("aid") if isinstance(data, dict) else None
        out = {"aid": aid, "ok": not errors, "errors": errors,
               "derived": {} if errors else derived_values(aid, data, strict)}
        print(json.dumps(out, sort_keys=True, indent=2))
        return 1 if errors else 0
    if errors:
        print("\n".join(errors))
        return 1
    aid = data["aid"]
    print("OK")
    print(f"  aid: {aid}")
    print(f"  expected size: {size_text(expected_size(aid, data))}")
    if aid == "key_turner":
        print(f"  slot: {size_text(slot_size(data))}")
    elif aid == "button_hook":
        print(f"  loop opening: {hook_opening(data):.1f} mm")
    elif aid == "jar_opener":
        print("  step diameters: " + ", ".join(f"{d:.1f}" for d in jar_steps(data)) + " mm")
    else:
        print(f"  bore: {pen_bore(data):.1f} mm, flat-side wall estimate: {pen_wall(data):.2f} mm")
        if strict:
            print(f"  strict: exact flat-side wall {pen_flat_wall(data):.2f} mm, "
                  f"wall under a dimple {pen_dimple_wall(data):.2f} mm")
    return 0


def cmd_presets(strict=False):
    print(BANNER)
    errors = write_presets(strict=strict)
    if errors:
        print("\n".join(errors))
        return 1
    print(f"Wrote {len(AIDS)} preset files ({len(PRESETS)} synthetic presets, all valid)")
    for name in PRESETS:
        print(f"  {name}: {summary(PRESETS[name][0], preset_params(name))}")
    if strict:
        print("Strict checks (AID019, AID020): all presets pass")
    return 0


def card_text(name, root=ROOT, material="PLA", infill=100, shell=0.5):
    """Plain text card for one preset. The mass comes from out/<preset>.stl when it exists."""
    aid = PRESETS[name][0]
    p = preset_params(name)
    lines = [f"{name}", f"Aid:           {aid}", "Key sizes:"]
    for key, kind, _rng, _default in PARAMS[aid]:
        value = fmt_value(p[key])
        lines.append(f"  {key + ':':20s}{value}" + (" mm" if kind in (FLOAT,) else ""))
    lines.append(f"Expected size: {size_text(expected_size(aid, p))}")
    stl = os.path.join(root, OUT_DIR, f"{name}.stl")
    label = f"{'Mass (' + material + '):':15s}"
    custom = material != "PLA" or infill != 100
    if os.path.exists(stl):
        volume = stl_volume(read_stl(stl)) / 1000
        mass = print_mass_g(volume, material, infill, shell)
        how = (f"{material}, {infill:g} percent infill, shell fraction {shell:g}" if custom
               else "solid")
        lines.append(f"{label}{mass:.0f} g {how}, from {OUT_DIR}/{name}.stl")
    else:
        lines.append(f"{label}not known until the part is rendered (python aids.py render)")
        if custom:
            lines.append(f"  ({material}, {infill:g} percent infill, shell fraction {shell:g})")
    lines.append("Print notes:")
    lines += [f"  - {note}" for note in PRINT_NOTES[aid]]
    lines.append("Not a medical device. Check the aid with the user before regular use. "
                 "Stop use if a part cracks or the key, pen, or lid slips.")
    return "\n".join(lines)


def cmd_card(name, material="PLA", infill=100, shell=0.5):
    if name not in PRESETS:
        print(f"Unknown preset '{name}'. Presets: {', '.join(PRESETS)}", file=sys.stderr)
        return 2
    # "not a <= x <= b" also catches NaN.
    if not 0 <= infill <= 100:
        print(f"--infill must be 0..100, got {infill:g}", file=sys.stderr)
        return 2
    if not 0 <= shell <= 1:
        print(f"--shell-fraction must be 0..1, got {shell:g}", file=sys.stderr)
        return 2
    print(card_text(name, material=material, infill=infill, shell=shell))
    return 0


def build_parser():
    parser = argparse.ArgumentParser(prog="aids.py", description=BANNER)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("check", help="validate one JSON file")
    p.add_argument("file")
    p.add_argument("--strict", action="store_true", help="also run AID019 and up")
    p.add_argument("--format", choices=("text", "json"), default="text")
    p = sub.add_parser("presets", help="validate presets and write the OpenSCAD preset files")
    p.add_argument("--strict", action="store_true", help="also run AID019 and up")
    p = sub.add_parser("render", help="render presets with OpenSCAD and check the files")
    p.add_argument("--only", metavar="PRESET")
    p = sub.add_parser("card", help="print a summary card")
    p.add_argument("preset")
    p.add_argument("--material", choices=list(DENSITY), default="PLA")
    p.add_argument("--infill", type=float, default=100, metavar="PCT")
    p.add_argument("--shell-fraction", type=float, default=0.5, metavar="F")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    if args.command == "check":
        return cmd_check(args.file, args.strict, args.format)
    if args.command == "presets":
        return cmd_presets(args.strict)
    if args.command == "render":
        return cmd_render(args.only)
    return cmd_card(args.preset, args.material, args.infill, args.shell_fraction)


if __name__ == "__main__":
    sys.exit(main())

# daily-living-aids

[![ci](https://github.com/andrew-myers-collab/daily-living-aids/actions/workflows/ci.yml/badge.svg)](https://github.com/andrew-myers-collab/daily-living-aids/actions/workflows/ci.yml)

> **These aids are not medical devices. Test each print with the user. Stop use if a part cracks or the key, pen, or lid slips.**

Small aids such as a key turner, a button hook, a jar opener, and a pen grip help people with limited hand
strength, but one fixed size does not fit every key, jar, or pen. This project makes the four aids from a
few measurements. A Python script (`aids.py`, standard library only) validates each measurement set, and an
OpenSCAD model renders it. Eight synthetic presets (two per aid) show the range.

## Quick start

```
python aids.py check samples/my_key.json   # check one key turner from its measurements
python aids.py presets                     # validate the 8 presets and write presets/*.json
python aids.py render                      # needs OpenSCAD 2021.01 or later; writes out/*.stl and out/*_iso.png
python aids.py card KEY-M                  # print a summary card
python aids.py check samples/extra/AID019_pen_flat_wall.json --strict   # strict rules AID019, AID020
python aids.py check samples/my_key.json --format json                  # machine-readable result
python aids.py card PEN-M --material PETG --infill 20                   # mass for a part with infill
python -m unittest discover -s tests -t .  # tests, no OpenSCAD needed
```

OpenSCAD is optional for everything except `render`. If it is missing, `render` prints how to install it and
exits with code 0. On Linux without a display, run `xvfb-run -a python aids.py render`.

Exit codes: 0 OK, 1 validation or render check failed, 2 usage error, unknown preset, or unreadable file.

## Sample output

```
$ python aids.py presets
Daily living aids. Not a medical device. Check every aid with the user before regular use.
Wrote 4 preset files (8 synthetic presets, all valid)
  KEY-M: 41.0 x 80.0 x 16.0 mm, slot 25.5 x 2.9 x 18.0 mm
  KEY-L: 49.0 x 110.0 x 16.0 mm, slot 33.5 x 4.0 x 18.0 mm
  HOOK-M: 25.0 x 135.0 x 25.0 mm, loop opening 6.0 mm wide
  HOOK-L: 35.0 x 165.0 x 35.0 mm, loop opening 6.0 mm wide
  JAR-M: 198.0 x 98.0 x 36.0 mm, steps 90.0 / 75.0 / 60.0 / 45.0 mm
  JAR-NOHANDLE: 98.0 x 98.0 x 36.0 mm, steps 90.0 / 75.0 / 60.0 / 45.0 mm
  PEN-M: 22.4 x 21.0 x 40.0 mm, bore 9.2 mm
  PEN-THICK: 29.9 x 28.0 x 40.0 mm, bore 12.2 mm

$ python aids.py check samples/invalid/AID010_key_turner_thin_slot_wall.json
AID010: slot walls are under 3 mm (handle_thickness minus slot thickness is 5.00 mm, needs 6)
```

`python aids.py render` prints one line per preset: triangle count, check result, volume, and the mass of
a solid PLA part (1.24 g/cm3). The numbers appear after the first CI run (see below).

## Sample renders

These images and this log come from the `render` job of the GitHub Actions workflow (real OpenSCAD output).

![HOOK-L_iso](docs/renders/HOOK-L_iso.png)
![HOOK-M_iso](docs/renders/HOOK-M_iso.png)
![JAR-M_iso](docs/renders/JAR-M_iso.png)
![JAR-NOHANDLE_iso](docs/renders/JAR-NOHANDLE_iso.png)
![KEY-L_iso](docs/renders/KEY-L_iso.png)
![KEY-M_iso](docs/renders/KEY-M_iso.png)
![PEN-M_iso](docs/renders/PEN-M_iso.png)
![PEN-THICK_iso](docs/renders/PEN-THICK_iso.png)

```text
Daily living aids. Not a medical device. Check every aid with the user before regular use.
  KEY-M: 580 triangles, checks OK, volume 48.7 cm3, mass 60 g (PLA)
  KEY-L: 580 triangles, checks OK, volume 80.7 cm3, mass 100 g (PLA)
  HOOK-M: 4748 triangles, checks OK, volume 49.5 cm3, mass 61 g (PLA)
  HOOK-L: 4748 triangles, checks OK, volume 125.3 cm3, mass 155 g (PLA)
  JAR-M: 1772 triangles, checks OK, volume 180.4 cm3, mass 224 g (PLA)
  JAR-NOHANDLE: 1756 triangles, checks OK, volume 150.2 cm3, mass 186 g (PLA)
  PEN-M: 2612 triangles, checks OK, volume 10.9 cm3, mass 13 g (PLA)
  PEN-THICK: 2700 triangles, checks OK, volume 19.9 cm3, mass 25 g (PLA)
```

## How to measure

Use calipers. Measure at the widest point and add nothing; the model adds the clearances. All lengths are in mm.
Print a test piece first. Change one value at a time and check the result with the user.

## The four aids

All parameters are in `aids.py` (the single source for ranges and defaults) and repeated in the top of each
`.scad` file, so you can also open a `.scad` file in the OpenSCAD customizer.

### Key turner (`key_turner.scad`)

A flat paddle with a slot for the key bow. With `screw_hole`, a 3.2 mm hole crosses the slot at mid depth
for an M3 screw through the ring hole of the key.

| Parameter | Range | Default | How to measure |
|---|---|---|---|
| key_bow_width | 15..35 | 25 | widest part of the key head |
| key_bow_thickness | 1.5..4.0 | 2.4 | thickness of the key head |
| key_bow_depth | 10..30 | 18 | how far the head sits in the slot |
| slot_clearance | 0.1..0.5 | 0.25 | gap on each side of the key |
| handle_length | 50..120 | 80 | paddle length |
| handle_thickness | 10..25 | 16 | paddle thickness |
| screw_hole | true, false | true | M3 hole through the slot |

The paddle is `handle_length` long and `key_bow_width + 16` wide. Print notes: stand it on the closed end so
the slot points up, no supports.

### Button hook (`button_hook.scad`)

A round handle and a flat printed teardrop loop. All loop edges have a 1 mm rounding. No wire, no sharp hook.

| Parameter | Range | Default | How to measure |
|---|---|---|---|
| handle_diameter | 15..40 | 25 | the grip the user can close a hand around |
| handle_length | 60..140 | 100 | handle length |
| loop_width | 8..20 | 12 | outer width of the loop |
| loop_length | 20..50 | 35 | length of the loop past the handle |
| loop_thickness | 2.5..5.0 | 3.0 | thickness and side wall of the loop |

The loop opening is `loop_width - 2 * loop_thickness` wide. Print notes: lay the handle on its side and
support the loop. Sand the loop edges.

### Jar opener (`jar_opener.scad`)

A stepped pocket. Step 0 is the largest, at the open face. Each step has 1.5 mm triangular ribs. A handle
bar (25 x 12 mm) points to +X.

| Parameter | Range | Default | How to measure |
|---|---|---|---|
| lid_min | 30..100 | 45 | smallest lid diameter to open |
| lid_max | 50..130 | 90 | largest lid diameter to open |
| step_count | 2..6 (whole) | 4 | number of steps |
| step_height | 6..15 | 8 | height of each step |
| rib_count | 0..24 (whole) | 12 | ribs per step |
| handle_length | 0..150 | 100 | 0 for no handle, or 40 or more |
| wall | 3..6 | 4 | wall around the largest step |

Step `i` has the inner diameter `lid_max - i * (lid_max - lid_min) / (step_count - 1)`. Ribs reduce the
inner diameter of a step by 3 mm at the rib tips. Print notes: floor on the bed, pocket up, no supports.

### Pen grip (`pen_grip.scad`)

A rounded triangular body with a bore. The body is the hull of three circles of diameter `grip_diameter / 2`;
its corners reach `grip_diameter / 2` from the axis.

| Parameter | Range | Default | How to measure |
|---|---|---|---|
| pen_diameter | 6..14 | 9 | pen barrel diameter |
| grip_diameter | 15..35 | 24 | outer size (corner to axis, times 2) |
| grip_length | 25..60 | 40 | grip length |
| finger_dimples | 0 or 3 | 3 | three 10 mm dimples, 2 mm deep, at the corners |
| split | true, false | true | 1.2 mm slot over the full length |
| fit_allowance | -0.3..0.5 | 0.2 | added to the pen diameter for the bore |

Print notes: upright, no supports.

## Validation rules

Range checks run first. Cross checks run only when all range checks pass.

| ID | Rule |
|---|---|
| AID001 | Unknown aid or key (keys of another aid are errors) |
| AID002 | Missing key |
| AID003 | Not a number, not whole where a whole number is needed (a true or false value is not a number) |
| AID004 | Out of range |
| AID005 | Choice not allowed (true or false, or 0 or 3) |
| AID010 | Key turner: handle_thickness - (key_bow_thickness + 2 * slot_clearance) < 6 (slot walls under 3 mm) |
| AID011 | Key turner: key_bow_depth > handle_length - 30 |
| AID012 | Button hook: loop_width - 2 * loop_thickness < 4 |
| AID013 | Button hook: loop_length < 2 * loop_width |
| AID014 | Jar opener: lid_max <= lid_min + 10 |
| AID015 | Jar opener: step drop (lid_max - lid_min) / (step_count - 1) < 6 |
| AID016 | Pen grip: (grip_diameter / 2 - bore / 2) * 0.75 < 2.0 |
| AID017 | Pen grip: split is true and pen_diameter < 7 |
| AID018 | Jar opener: handle_length above 0 and under 40 |
| AID019 | Pen grip, `--strict` only: exact flat-side wall `0.375 * grip_diameter - bore / 2` < 2.0 |
| AID020 | Pen grip, `--strict` only: finger_dimples is 3 and `grip_diameter / 2 - bore / 2 - 2` < 2.0 |

`render` checks every STL: bounding box within 0.5 mm of the Python formulas, volume above zero. It also
checks that every PNG has the PNG signature and is over 2000 bytes.

### Strict checks (`--strict`)

`check FILE --strict` and `presets --strict` also run the rules AID019 and up (function `extra_checks`).
Without the flag, the output and exit codes are the same as before. The strict rules run only when all
range checks pass. AID016 stays as it is; AID019 is the exact version of the same wall.

- AID019, exact flat-side wall of the pen grip. The hull corners sit on a circle of radius `g / 4` and have
  radius `g / 4`, so a flat side is `g / 8 + g / 4 = 0.375 * g` from the axis. The wall is
  `0.375 * grip_diameter - bore / 2`. For PEN-M: `9.0 - 4.6 = 4.4` mm.
- AID020, wall under a finger dimple. A dimple sinks 2 mm into the corner wall, so the wall under it is
  `grip_diameter / 2 - bore / 2 - 2`. The rule runs only when `finger_dimples` is 3.

```
$ python aids.py check samples/extra/AID019_pen_flat_wall.json --strict
AID019: exact flat-side wall is 0.875 mm, under 2.0 mm
$ python aids.py check samples/extra/AID020_pen_dimple_wall.json --strict
AID020: wall under a finger dimple is 1.900 mm, under 2.0 mm
$ python aids.py presets --strict
...
Strict checks (AID019, AID020): all presets pass
```

The planted sets are in `samples/extra/`. Without `--strict`, both files pass. All 8 presets pass with
`--strict`. For a valid pen grip, `check --strict` adds one line with the exact flat-side wall and the wall
under a dimple.

### JSON output (`check --format json`)

`check FILE --format json` prints one JSON object with sorted keys: `aid`, `ok`, `errors`, `derived`.
`errors` holds the same lines as the text output, including `--strict` findings. `derived` holds the
expected size and the aid values (slot, loop opening, step diameters, or bore and walls) when the set is
valid, and `{}` when it is not. The exit codes do not change: 0 valid, 1 invalid, 2 unreadable file (text
message on stderr). The default `--format text` output is unchanged.

```
$ python aids.py check samples/extra/AID020_pen_dimple_wall.json --strict --format json
{
  "aid": "pen_grip",
  "derived": {},
  "errors": [
    "AID020: wall under a finger dimple is 1.900 mm, under 2.0 mm"
  ],
  "ok": false
}
```

## Card mass with material and infill

`card PRESET [--material PLA|PETG|TPU] [--infill PCT] [--shell-fraction F]`

| Option | Values | Default |
|---|---|---|
| `--material` | PLA (1.24 g/cm3), PETG (1.27 g/cm3), TPU (1.21 g/cm3) | PLA |
| `--infill` | 0..100 percent | 100 |
| `--shell-fraction` | 0..1, share of the volume that prints solid (walls, top, bottom) | 0.5 |

The mass is `density * volume * (F + (1 - F) * infill / 100)`, with the volume from `out/PRESET.stl`. With
the defaults, the card text is the same as before (`Mass (PLA): ... g solid`). When the material or the
infill is not the default, the mass line names both. An infill outside 0..100 or a shell fraction outside
0..1 exits with code 2. Before a render, the card still says that the mass is not known.

```
$ python aids.py card PEN-M --material PETG --infill 20
...
Mass (PETG):   not known until the part is rendered (python aids.py render)
  (PETG, 20 percent infill, shell fraction 0.5)
```

After a render, the same line reads for example `Mass (PETG):   8 g PETG, 20 percent infill, shell fraction 0.5`.

## Design notes

- One Python file holds ranges, defaults, presets, expected sizes, STL and PNG checks, and the card. The
  `.scad` files use the same formulas, so a mismatch shows up as a failed bounding box check in CI.
- Presets are written in the OpenSCAD parameter set format "1" (values are strings) and rendered with
  `openscad -p FILE -P PRESET`.
- No `minkowski()`. Chamfers and roundings use `hull()` and `rotate_extrude()`. The code targets OpenSCAD 2021.01.
- The mass on a card comes from the rendered STL (`out/PRESET.stl`). Before a render, the card says it is not known.
- New rules (AID019 and up) live in `extra_checks()` and run only with `--strict`, so `validate()` and the
  old output stay the same. Their planted samples are in `samples/extra/`.

## Limits

- All limits and constants are this project's design choices. No public standard sets sizes for these aids.
- The project makes no claim about torque, strength, or that an aid suits a condition.
- AID016 still uses a fixed factor of 0.75 for the flat side of the pen grip (an estimate). Use `--strict` for the
  exact flat-side wall (AID019) and the wall under a finger dimple (AID020). Without the flag, these walls are
  not checked. Check the printed wall.
- The infill mass uses one shell fraction for the whole part. The real shell share depends on the slicer
  settings and the part shape, so the value is an estimate. The densities are typical values, not data
  from a specific filament.
- The OpenSCAD models run only in CI here. They were not rendered on the machine that wrote this code.
- Other aids, metal parts, springs, moving parts, and a GUI are out of scope.

## Data

All data is synthetic. The presets and samples are made-up measurements, not taken from any person, key, jar, or pen.

## License

MIT. See `LICENSE`.

// Shared modules for the daily living aids. Needs OpenSCAD 2021.01 or later.
// No minkowski(): rounded and chamfered shapes use hull() and rotate_extrude().

// Box with its corner at the origin and chamfered edges (c mm on all 12 edges).
module chamfer_box(size, c) {
    hull() {
        translate([c, c, 0]) cube([size[0] - 2 * c, size[1] - 2 * c, size[2]]);
        translate([c, 0, c]) cube([size[0] - 2 * c, size[1], size[2] - 2 * c]);
        translate([0, c, c]) cube([size[0], size[1] - 2 * c, size[2] - 2 * c]);
    }
}

// Round handle: a cylinder of diameter d and length len along +Y, from y = 0.
// Both end edges have a rounding of radius r.
module rounded_handle(d, len, r = 1, steps = 8) {
    rad = d / 2;
    arc_low = [for (i = [0 : steps]) let (t = -90 + 90 * i / steps)
        [rad - r + r * cos(t), r + r * sin(t)]];
    arc_high = [for (i = [0 : steps]) let (t = 90 * i / steps)
        [rad - r + r * cos(t), len - r + r * sin(t)]];
    rotate([-90, 0, 0])
        rotate_extrude()
            polygon(concat([[0, 0]], arc_low, arc_high, [[0, len]]));
}

// Button hook: a round handle (axis along +Y) and a flat printed loop. All lengths in mm.
// The loop lies in the X-Y plane, centered on Z = 0. Its edges have a 1 mm rounding.
use <common.scad>;

handle_diameter = 25;    // [15:40]
handle_length = 100;     // [60:140]
loop_width = 12;         // [8:20]
loop_length = 35;        // [20:50]
loop_thickness = 3.0;    // [2.5:0.1:5.0]

$fn = 64;

edge = 1;                // edge rounding in mm
neck_d = 4;              // loop circle at the handle
y_end = handle_length;   // handle end face
y_tip = handle_length + loop_length - loop_width / 2;   // center of the tip circle
open_w = loop_width - 2 * loop_thickness;
steps = 4;               // slices per rounded edge

// Outer shape of the loop: a teardrop, the hull of two circles.
module outer2d() {
    hull() {
        translate([0, y_end]) circle(d = neck_d);
        translate([0, y_tip]) circle(d = loop_width);
    }
}

// Opening: a teardrop that starts past the neck and ends at the tip circle.
module opening2d() {
    hull() {
        translate([0, y_end + 4 + loop_thickness]) circle(d = 1);
        translate([0, y_tip]) circle(d = open_w);
    }
}

// One thin slice of a 2D shape, grown or shrunk by d, at height z.
module slice(z, h, d) {
    translate([0, 0, z]) linear_extrude(height = h) offset(delta = d) children();
}

// Loop body with rounded outer edges (a hull of three slice sizes per quarter arc).
module loop_solid() {
    z_mid = edge * (1 - cos(45));
    hull() {
        slice(0, loop_thickness, -edge) outer2d();
        slice(z_mid, loop_thickness - 2 * z_mid, -(edge - edge * sin(45))) outer2d();
        slice(edge, loop_thickness - 2 * edge, 0) outer2d();
    }
}

// Opening with a rounded mouth on both faces (a union of small hulls).
module opening_cut() {
    translate([0, 0, -1]) linear_extrude(height = loop_thickness + 2) opening2d();
    for (i = [0 : steps - 1]) {
        a0 = 90 * i / steps;
        a1 = 90 * (i + 1) / steps;
        z0 = edge * (1 - cos(a0));
        z1 = edge * (1 - cos(a1));
        o0 = edge * (1 - sin(a0));
        o1 = edge * (1 - sin(a1));
        hull() {
            slice(z0, 0.01, o0) opening2d();
            slice(z1, 0.01, o1) opening2d();
        }
        hull() {
            slice(loop_thickness - z0 - 0.01, 0.01, o0) opening2d();
            slice(loop_thickness - z1 - 0.01, 0.01, o1) opening2d();
        }
    }
}

union() {
    rounded_handle(handle_diameter, handle_length, 1);
    translate([0, 0, -loop_thickness / 2])
        difference() {
            loop_solid();
            opening_cut();
        }
}

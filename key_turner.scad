// Key turner: a flat paddle with a slot for the key bow. All lengths in mm.
// Axes: X = paddle width, Y = paddle length (slot opens at +Y), Z = paddle thickness.
use <common.scad>;

key_bow_width = 25;        // [15:35]
key_bow_thickness = 2.4;   // [1.5:0.1:4.0]
key_bow_depth = 18;        // [10:30]
slot_clearance = 0.25;     // [0.1:0.05:0.5]
handle_length = 80;        // [50:120]
handle_thickness = 16;     // [10:25]
screw_hole = true;

$fn = 64;

margin = 8;      // paddle material beside the key bow
chamfer = 3;     // chamfer on all paddle edges
hole_d = 3.2;    // hole for an M3 screw

paddle_width = key_bow_width + 2 * margin;
slot_w = key_bow_width + 2 * slot_clearance;
slot_t = key_bow_thickness + 2 * slot_clearance;

difference() {
    translate([-paddle_width / 2, 0, 0])
        chamfer_box([paddle_width, handle_length, handle_thickness], chamfer);
    // Slot: opens at the +Y end, centered in X and Z.
    translate([-slot_w / 2, handle_length - key_bow_depth, (handle_thickness - slot_t) / 2])
        cube([slot_w, key_bow_depth + 1, slot_t]);
    // Screw hole: crosses the slot at its mid depth, along Z.
    if (screw_hole)
        translate([0, handle_length - key_bow_depth / 2, -1])
            cylinder(d = hole_d, h = handle_thickness + 2);
}

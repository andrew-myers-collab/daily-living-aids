// Pen grip: a rounded triangular body with a bore for the pen. All lengths in mm.
// Axis along Z. The split slot is at the bottom flat side (-Y).
$fn = 64;

pen_diameter = 9;     // [6:14]
grip_diameter = 24;   // [15:35]
grip_length = 40;     // [25:60]
finger_dimples = 3;   // [0, 3]
split = true;
fit_allowance = 0.2;  // [-0.3:0.1:0.5]

slot_width = 1.2;
dimple_d = 10;
dimple_sink = 2;

ring = grip_diameter / 4;   // radius of the three corner circles and of the circle they sit on
bore = pen_diameter + fit_allowance;
corners = [90, 210, 330];   // corner angles in degrees

// Hull of three circles of diameter grip_diameter / 2; corners reach grip_diameter / 2 from the axis.
module body2d() {
    hull()
        for (a = corners)
            translate([ring * cos(a), ring * sin(a)]) circle(r = ring);
}

difference() {
    linear_extrude(height = grip_length) body2d();
    translate([0, 0, -1]) cylinder(d = bore, h = grip_length + 2);
    // Three finger dimples at the corners, sunk 2 mm into the surface.
    if (finger_dimples == 3)
        for (a = corners)
            rotate([0, 0, a])
                translate([grip_diameter / 2 + dimple_d / 2 - dimple_sink, 0, grip_length / 2])
                    sphere(d = dimple_d);
    // Split slot over the full length, from the bore to the outside.
    if (split)
        translate([-slot_width / 2, -grip_diameter, -1])
            cube([slot_width, grip_diameter, grip_length + 2]);
}

// Jar opener: a stepped cone pocket with ribs. All lengths in mm.
// Axis along Z. The open face is at the top (print with the floor on the bed).
// The largest step is at the open face. The handle bar points to +X.
$fn = 64;

lid_min = 45;        // [30:100]
lid_max = 90;        // [50:130]
step_count = 4;      // [2:6]
step_height = 8;     // [6:15]
rib_count = 12;      // [0:24]
handle_length = 100; // [0:150]
wall = 4;            // [3:6]

rib_height = 1.5;
bar_width = 25;
bar_thickness = 12;

n = step_count;
body_r = lid_max / 2 + wall;
body_h = n * step_height + wall;

// Inner diameter of step i (step 0 is the largest, at the open face).
function step_d(i) = lid_max - i * (lid_max - lid_min) / (n - 1);

// Cross section of one step: a circle with triangular ribs cut out of it.
module step2d(d) {
    difference() {
        circle(d = d);
        if (rib_count > 0)   // a range such as [0 : -1] is not empty in old versions
          for (k = [0 : rib_count - 1])
            rotate(k * 360 / rib_count)
                polygon([[d / 2 + 0.5, -1.2], [d / 2 + 0.5, 1.2], [d / 2 - rib_height, 0]]);
    }
}

module pocket() {
    for (i = [0 : n - 1]) {
        z0 = body_h - (i + 1) * step_height;
        // Each step reaches 0.01 into the larger step above it; the top step passes the face.
        translate([0, 0, z0])
            linear_extrude(height = step_height + (i == 0 ? 1 : 0.01))
                step2d(step_d(i));
    }
}

difference() {
    union() {
        cylinder(r = body_r, h = body_h);
        if (handle_length > 0)
            translate([0, -bar_width / 2, 0])
                cube([body_r + handle_length, bar_width, bar_thickness]);
    }
    pocket();
}

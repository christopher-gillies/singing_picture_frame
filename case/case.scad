// Case for the version 2 PCB, speaker, 3 x AA holder and a panel button.
// All sizes in mm. Change a value, press F6 to render, F7 to export an STL.
// Export every part at once with case/export.sh.
//
// The box is drawn seen from the open back: x to the right, y up, z toward you.
// The floor of the box (z = 0) is the FRONT face, with the speaker grille.

part = "assembly"; // [assembly, box, lid, clamp, fit_test, check_box, check_lid]

/* [Measure these on your own parts] */
speaker_long    = 31;    // speaker body, across the sides WITHOUT ears
speaker_short   = 28;    // speaker body, between the two ears
speaker_ears    = 44;    // tip to tip over the ears
speaker_depth   = 15;    // front to back
ear_width       = 11;
battery_length  = 70;
battery_width   = 49;
battery_height  = 19.6;
button_hole     = 12.2;  // panel button's thread + 0.2
button_body     = 16;    // nut or body behind the panel, at its widest

/* [Box] */
wall     = 2.4;
floor_t  = 2.4;
lid_t    = 3;
depth    = 31;           // inside, front face to lid
corner_r = 4;
usb_hole = true;         // opening for the Nano's USB cable
screw_d  = 2.8;          // M3 screws cut their own thread in this

/* [Hidden] */
$fn = 48;
eps = 0.01;
post   = 8;              // lid screw posts, square, one in each corner
strip  = post + 1;       // room for them above the PCB and below the batteries
fit    = 0.5;            // play around the speaker and battery holder, per side

// PCB, from pcb/singing_frame.kicad_pcb (measured from its top left corner)
pcb_w = 84;  pcb_h = 56;  pcb_t = 1.6;  standoff = 5;
pcb_holes = [[3.5, 3.5], [80.5, 3.5], [3.5, 52.5], [80.5, 52.5]];
nano_mid = 18.62;        // Nano's centre line, down from the PCB's top edge
usb_z = standoff + pcb_t + 8.5 + 2.5 + 1.6 + 2;  // socket, header, Nano, half USB

bay_w = battery_length + 2*fit;
bay_h = battery_width + 2*fit;
rib = 2;
pocket_w = speaker_long + 2*fit;
pocket_h = speaker_short + 2*fit;
ledge = 1.2;             // keeps the cone's edge off the grille

inner_w = max(1 + pcb_w + button_body + 12, 1 + bay_w + rib + 1 + pocket_w + 2*rib + 1);
inner_h = strip + pcb_h + 9 + bay_h + strip;

pcb_x = 1;
pcb_top = inner_h - strip;
bay_x = 1;
bay_y = strip;
spk_x = inner_w - 1 - rib - pocket_w/2;
spk_y = bay_y + bay_h/2;
btn_x = pcb_x + pcb_w + 1 + button_body/2;   // between the PCB and the corner post
btn_z = depth/2;
lid_posts = [for (x = [post/2, inner_w - post/2], y = [post/2, inner_h - post/2]) [x, y]];
clamp_pts = [[11, speaker_short/2 + 6.5], [-11, -speaker_short/2 - 6.5]];
clamp_z = ledge + speaker_depth;

// Plate w x h x t with rounded corners
module rrect(w, h, r, t) linear_extrude(t) translate([r, r]) offset(r) square([w - 2*r, h - 2*r]);

// Empty box: walls and front face
module shell() {
    difference() {
        translate([-wall, -wall, -floor_t]) hull() {
            translate([1, 1, 0]) rrect(inner_w + 2*wall - 2, inner_h + 2*wall - 2, corner_r - 1, eps);
            translate([0, 0, 1]) rrect(inner_w + 2*wall, inner_h + 2*wall, corner_r, depth + floor_t - 1);
        }
        rrect(inner_w, inner_h, corner_r - wall, depth + 1);
    }
}

// Pocket, ledge and clamp posts for the speaker
module speaker_mount() {
    translate([spk_x, spk_y, 0]) {
        difference() {
            translate([-pocket_w/2 - rib, -pocket_h/2 - rib, 0])
                cube([pocket_w + 2*rib, pocket_h + 2*rib, ledge + 6]);
            translate([-pocket_w/2, -pocket_h/2, ledge]) cube([pocket_w, pocket_h, 20]);
            translate([0, 0, -eps]) cylinder(d = speaker_short + 2, h = 20);
            // gaps for the ears (above, below) and the wire (either side)
            translate([-ear_width/2 - 1, -50, ledge]) cube([ear_width + 2, 100, 20]);
            translate([-50, -4, ledge]) cube([100, 8, 20]);
        }
        for (p = clamp_pts) translate(p) difference() {
            translate([0, 0, -eps]) cylinder(d = 7, h = clamp_z);
            translate([0, 0, clamp_z - 10]) cylinder(d = screw_d, h = 20);
        }
    }
}

// Holes in front of the speaker, to subtract
module grille() {
    pitch = 4;
    translate([spk_x, spk_y, -floor_t - 1])
        for (i = [-5:5], j = [-5:5]) {
            x = (i + j/2)*pitch;  y = j*pitch*sqrt(3)/2;
            if (norm([x, y]) <= speaker_short/2 - 1.5)
                translate([x, y, 0]) cylinder(d = 2.6, h = floor_t + 2, $fn = 20);
        }
}

// Low walls that locate the battery holder
module battery_ribs() {
    h = 8;  l = 12;
    // The box's left wall holds that end; ribs hold the other three sides.
    difference() {
        translate([0, bay_y - rib, 0]) cube([bay_x + bay_w + rib, bay_h + 2*rib, h]);
        translate([-1, bay_y, -1]) cube([bay_x + bay_w + 1, bay_h, h + 2]);
        translate([bay_x + l, -1, -1]) cube([bay_w - 2*l, inner_h, h + 2]);
        translate([bay_x, bay_y + l, -1]) cube([bay_w + 10, bay_h - 2*l, h + 2]);
    }
}

// The printed box, front face down
module box() {
    difference() {
        union() {
            shell();
            // lid screw posts, joined to the corners
            intersection() {
                rrect(inner_w, inner_h, corner_r - wall, depth);
                for (p = lid_posts) translate([p.x - post/2, p.y - post/2, -eps])
                    cube([post, post, depth]);
            }
            for (h = pcb_holes) translate([pcb_x + h.x, pcb_top - h.y, -eps]) cylinder(d = 7, h = standoff);
            speaker_mount();
            battery_ribs();
        }
        for (p = lid_posts) translate([p.x, p.y, depth - 14]) cylinder(d = screw_d, h = 20);
        for (h = pcb_holes) translate([pcb_x + h.x, pcb_top - h.y, -0.8]) cylinder(d = screw_d, h = 20);
        grille();
        translate([btn_x, inner_h - 1, btn_z]) rotate([-90, 0, 0]) cylinder(d = button_hole, h = wall + 2);
        if (usb_hole) translate([-wall - 1, pcb_top - nano_mid - 7, usb_z - 5.5]) cube([wall + 2, 14, 11]);
    }
}

// Drawn in place on the box; the inside is toward -z.
module lid() {
    gap = 0.3;  lip = 1.6;  lip_h = 2;
    press = depth - battery_height - 1;      // 1 mm left for a foam pad
    difference() {
        union() {
            translate([-wall, -wall, depth]) rrect(inner_w + 2*wall, inner_h + 2*wall, corner_r, lid_t);
            translate([0, 0, depth - lip_h]) difference() {
                translate([gap, gap, 0]) cube([inner_w - 2*gap, inner_h - 2*gap, lip_h + eps]);
                translate([gap + lip, gap + lip, -1]) cube([inner_w - 2*(gap + lip), inner_h - 2*(gap + lip), lip_h + 2]);
                for (p = lid_posts) translate([p.x - post/2 - 1, p.y - post/2 - 1, -1]) cube([post + 2, post + 2, lip_h + 1]);
            }
            for (x = [0.25, 0.75]) translate([bay_x + bay_w*x - 2, bay_y + bay_h/2 - 12, depth - press])
                cube([4, 24, press + eps]);
        }
        for (p = lid_posts) translate([p.x, p.y, depth - 1]) cylinder(d = 3.4, h = lid_t + 2);
    }
}

module clamp() {   // bar across the back of the speaker, drawn in place
    translate([spk_x, spk_y, clamp_z]) difference() {
        hull() for (p = clamp_pts) translate(p) cylinder(d = 8, h = 3);
        for (p = clamp_pts) translate([p.x, p.y, -1]) cylinder(d = 3.4, h = 6);
    }
}

// Stand-ins for the real parts, to look at and to check for collisions
module parts() {
    color("green") translate([pcb_x, pcb_top - pcb_h, standoff + 0.02]) difference() {
        cube([pcb_w, pcb_h, pcb_t]);
        for (h = pcb_holes) translate([h.x, pcb_h - h.y, -1]) cylinder(d = 3.2, h = 5);
    }
    translate([pcb_x, pcb_top, standoff + pcb_t + 0.05]) {
        color("#222") for (y = [11.05, 26.29]) translate([6.7, -y - 1.3, 0]) cube([38.2, 2.6, 11]);
        color("#222") for (y = [10.05, 28.08]) translate([54.7, -y - 1.3, 0]) cube([20.4, 2.6, 11]);
        color("royalblue") translate([4.5, -nano_mid - 9, 11]) cube([43.5, 18, 1.6]);
        color("silver") translate([3.2, -nano_mid - 3.9, 12.6]) cube([9, 7.8, 3.9]);
        color("silver") translate([42, -nano_mid - 2.6, 12.6]) cube([5, 5.2, 8.5]);   // ICSP pins
        color("royalblue") translate([54.7, -29.5, 11]) cube([20.5, 20.8, 1.6]);
        color("silver") translate([61, -26, 12.6]) cube([14.5, 14.5, 2]);
        color("limegreen") translate([8, -55.8, 0]) cube([11, 11, 14]);
        color("silver") translate([36, -46, 0]) cylinder(d = 8, h = 10.5);
        color("#222") translate([60, -51, 0]) cube([12, 12, 7.5]);
        color("#444") translate([54.2, -46, 0]) cube([2.6, 5.2, 20]);                 // plugged jumper wires
        color("#444") translate([67.4, -34.4, 0]) cube([5.2, 2.6, 20]);
        color("ivory") translate([74.8, -37.5, 0]) cube([5.4, 6.8, 12]);
    }
    color("#333") translate([spk_x, spk_y, ledge + 0.02]) {
        translate([-speaker_long/2, -speaker_short/2, 0]) cube([speaker_long, speaker_short, speaker_depth - 0.04]);
        translate([-ear_width/2, -speaker_ears/2, 3]) cube([ear_width, speaker_ears, 3]);
    }
    color("#555") translate([bay_x + fit, bay_y + fit, 0.02]) cube([battery_length, battery_width, battery_height]);
    color("crimson") translate([btn_x, inner_h - 25, btn_z]) rotate([-90, 0, 0]) {
        cylinder(d = button_hole - 0.2, h = 25 + wall + 4);
        cylinder(d = button_body, h = 24.9);
        translate([0, 0, 25 + wall + 0.1]) cylinder(d = 14, h = 2);
    }
}

if (part == "box") translate([0, 0, floor_t]) box();
if (part == "lid") translate([0, inner_h, depth + lid_t]) rotate([180, 0, 0]) lid();
if (part == "clamp") translate([0, 0, -clamp_z]) clamp();
// The speaker corner and the button hole, to try before the full print
if (part == "fit_test") {
    translate([0, 0, floor_t]) intersection() {
        box();
        translate([spk_x - pocket_w/2 - rib, spk_y - 25, -5]) cube([pocket_w + 2*rib, 50, clamp_z + 5]);
    }
    translate([spk_x - 11, spk_y + 27, 0]) difference() {
        translate([0, -3, 0]) cube([22, 23, wall]);
        translate([11, 9, -1]) cylinder(d = button_hole, h = 5);
    }
}
if (part == "assembly") { color("#e8dcc8") box(); parts(); color("orange") clamp(); }
if (part == "check_box") intersection() { union() { box(); clamp(); } parts(); }
if (part == "check_lid") intersection() { lid(); union() { box(); clamp(); parts(); } }

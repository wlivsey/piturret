// ============================================================================
// PiTurret parametric pan/tilt mount
// ----------------------------------------------------------------------------
// Editable CAD source for the 3D-printed hardware referenced in README.md
// ("5. 3D print coming ..."). Open in OpenSCAD, pick a VARIANT, and render /
// export STL. The matching numpy generator (generate.py) produces preview
// renders and ready-made STLs without OpenSCAD installed.
//
// Frame: +Z up, pan about Z, tilt about X, barrel points +Y. Units = mm.
// ============================================================================

/* [Variant] */
// "scout" = single compact SMG, "carbine" = single M4, "sentry" = dual M4
VARIANT = "carbine";          // [scout, carbine, sentry]
SHOW_GUNS = true;             // preview airsoft body envelope(s)

/* [Drivetrain - matches README BOM] */
nema17       = 42.3;          // NEMA 17 body width
nema_len     = 40;
bearing_od   = 112;          // lazy-susan turntable bearing
gt2_pulley_d = 18;            // 36T-equivalent drive pulley

/* [Derived per variant] */
gun_len  = (VARIANT=="scout") ? 420 : 780;
n_guns   = (VARIANT=="sentry") ? 2 : 1;
spacing  = (VARIANT=="sentry") ? 78 : 0;
cradle_w = (VARIANT=="scout") ? 70 : (VARIANT=="sentry") ? 190 : 80;
yoke_h   = (VARIANT=="scout") ? 95 : (VARIANT=="sentry") ? 120 : 110;

wall = 4;

// ---------------------------------------------------------------- base / pan
module pan_base() {
    color("#E8772E") cylinder(d=156, h=10, $fn=80);                  // base plate
    color("#b8bcc2") translate([0,0,10]) cylinder(d=bearing_od, h=8, $fn=80);
    color("#E8772E") translate([0,0,18]) cylinder(d=140, h=10, $fn=80); // turntable
    // pan stepper, shaft up, GT2 to turntable ring
    color("#3a3f44") translate([-100,-nema17/2,10]) cube([nema17,nema17,nema_len]);
    color("#9aa0a6") translate([-100,0,50]) cylinder(d=gt2_pulley_d,h=10,$fn=40);
}

// ---------------------------------------------------------------- yoke fork
module yoke_fork() {
    base_z = 28;
    up_x = cradle_w/2 + 12;
    color("#E8772E") translate([0,0,base_z]) translate([-75,-55,0]) cube([150,110,10]);
    for (sx=[-up_x,up_x])
        color("#E8772E") translate([sx-7,-35,base_z+10]) cube([14,70,yoke_h]);
    axle_z = base_z + 10 + yoke_h - 12;
    // tilt axle + pulley
    color("#9aa0a6") translate([-(cradle_w/2+20),0,axle_z]) rotate([0,90,0])
        cylinder(d=10,h=cradle_w+40,$fn=40);
    color("#9aa0a6") translate([up_x-8,0,axle_z]) rotate([0,90,0])
        cylinder(d=gt2_pulley_d,h=8,$fn=40);
    color("#3a3f44") translate([up_x+14,-nema17/2,axle_z-nema17/2])
        cube([nema_len,nema17,nema17]);
    cradle(axle_z);
}

// ---------------------------------------------------------------- gun cradle
module cradle(axle_z) {
    cradle_y = gun_len*0.55;
    color("#F0A35E") translate([0,0,axle_z+14]) translate([-cradle_w/2,-cradle_y/2,0])
        cube([cradle_w,cradle_y,8]);
    color("#F0A35E") translate([-20,-20,axle_z-6]) cube([40,40,26]); // axle hub
    xs = (n_guns==1) ? [0] : [-spacing/2, spacing/2];
    for (gx=xs) for (sy=[cradle_y*0.32, -cradle_y*0.30])
        color("#E8772E") translate([gx-20, sy-11, axle_z+22]) cube([40,22,40]);
    if (SHOW_GUNS) for (gx=xs) gun(gx, axle_z+14+44);
}

// ---------------------------------------------------------------- gun envelope
module gun(x0, gz) {
    rec=gun_len*0.30; bl=gun_len*0.42; st=gun_len*0.22;
    color("#20241f") {
        translate([x0,-rec/2,gz-17]) cube([34,rec,34]);                       // receiver
        translate([x0,rec/2,gz-1]) rotate([-90,0,0]) cylinder(d=14,h=bl,$fn=24); // barrel
        translate([x0,-rec/2-st,gz-11]) cube([26,st,26]);                     // stock
        translate([x0-10,-rec*0.1,gz-74]) cube([20,26,60]);                   // magazine
    }
}

// ---------------------------------------------------------------- assembly
pan_base();
yoke_fork();

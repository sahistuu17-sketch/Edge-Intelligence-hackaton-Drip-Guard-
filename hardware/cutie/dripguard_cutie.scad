// DripGuard v3: cutia unică pe stativ, model 3D după hardware/cutie/cutie_v3.png. Cote în mm.
// Stânga: compartimentul UMED (printat NEGRU, opac): camera de picurare, senzorul de picături,
//   senzorul de aer, clema cu servo SG90. Dreapta: compartimentul USCAT: Uno, ESP32-S3, LCD, joystick.
// Piese: PART = "carcasa" | "usa_umed" | "capac_uscat" | "cama" | "prindere" | "asamblat" | "interior"
//   openscad -D 'PART="carcasa"' -o carcasa.stl dripguard_cutie.scad
// Axe (înainte de oglindirea de la final): X = lățimea, Z = înălțimea, Y = adâncimea (0 = spatele, 80 = fața).
// MĂSURAȚI cu șublerul ch_d, tube_w, servo-ul și plăcile, apoi schimbați parametrii de mai jos.
PART = "toate";
$fn = 56;
tol = 0.4;                       // joc de imprimantă

W = 165; H = 210; D = 80;        // exterior
wall = 2.5;                      // pereți și spate
lid = 3;                         // ușa / capacul din față
WET = 55;                        // lățimea compartimentului umed; peretele anti-stropi: X 55..58
split = 3;
X0 = WET + split;                // începutul compartimentului uscat

// ---- partea umedă ----
cx = WET / 2;                    // axa camerei de picurare și a tubului
ty = 30;                         // adâncimea axei tubului (de la spate)
ch_d = 22;                       // Ø camerei de picurare — MĂSURAȚI (20–24)
ch_z = [116, 196];               // camera de picurare: de jos până sus
drop_z = 162;                    // axa LED / LDR: 10–20 mm sub vârful picăturii (vârful ≈ z 190)
tube_w = 4.2;                    // Ø exterior tub — MĂSURAȚI
air_z = 98;                      // axa senzorului de aer
servo_z = 60;                    // axa servo-ului
cam_r = 12;                      // distanța ax servo → axa tubului (10–15)
sg = [22.8, 22.7, 12.4];         // SG90: lungime, înălțime (de-a lungul axului), grosime — MĂSURAȚI
sg_tab_h = 15.6;                 // urechile, de la fundul servo-ului
sg_tab_span = 32.4;
shaft_off = 5.9;                 // axul față de capătul corpului
sx = cx - cam_r;                 // X-ul axului servo
// ---- partea uscată (de pe desen; Z = 210 − y_desen) ----
lcd_c = [X0 + 52, H - 28];  lcd_win = [72, 22];  lcd_holes = [75, 31];
joy_c = [X0 + 30, H - 75];  joy_d = 22;
leds = [[X0 + 62, H - 68], [X0 + 62, H - 80]];          // roșu = alarmă (Uno), verde = AI (ESP32)
buz_c = [X0 + 84, H - 96];
uno = [W - wall - 70, 20];       // colțul stânga-jos al Uno-ului pe spate (USB-B spre peretele drept)
uno_holes = [[14.0,2.5],[15.3,50.7],[66.1,7.6],[66.1,35.5]];   // găurile Uno R3 (oficial)
standoff = 6;
shelf_z = 80;                    // raftul ESP32-S3 (placa culcată, USB-C spre dreapta)
pole_d = 26;                     // Ø stâlpul stativului — MĂSURAȚI
bosses = [[6,6],[WET-6,6],[6,H-6],[WET-6,H-6],[X0+4,6],[W-6,6],[X0+4,H-6],[W-6,H-6]];

module carcasa() {
  difference() {
    union() {
      difference() {
        cube([W, D - lid, H]);
        translate([wall, wall, wall]) cube([WET - wall, D, H - 2*wall]);
        translate([X0, wall, wall]) cube([W - X0 - wall, D, H - 2*wall]);
      }
      // stâlpi pentru șuruburile ușii / capacului (M3 autofiletant)
      for (b = bosses) translate([b[0], 0, b[1]]) rotate([-90,0,0]) cylinder(d=7.4, h=D - lid);
      // --- umed: suporturile camerei de picurare (se prinde cu un clic din față) ---
      for (z = [ch_z[0], ch_z[1] - 8]) translate([wall, 0, z]) cube([WET - wall, ty + 6, 8]);
      // inelul senzorului de picături: LED și LDR față în față prin centrul camerei
      translate([wall, 0, drop_z - 5]) cube([WET - wall, ty + 6, 10]);
      // blocul senzorului de aer
      translate([5, 0, air_z - 8]) cube([WET - 10, ty + 6, 16]);
      // ghidaje U pentru tub
      for (z = [110, 74, 21]) translate([cx - 5, 0, z]) cube([10, ty + 4, 4]);
      // servo: placa pe care stau urechile + 2 stâlpi
      translate([sx - shaft_off + sg[0]/2 - 18, 0, servo_z - 10]) cube([4, wall + sg_tab_h, 20]);
      translate([sx - shaft_off + sg[0]/2 + 14, 0, servo_z - 10]) cube([4, wall + sg_tab_h, 20]);
      translate([sx - shaft_off + sg[0]/2 - 18, wall + sg_tab_h - 3, servo_z - 10]) cube([36, 3, 20]);
      // nicovala: braț rigid din peretele anti-stropi; tubul e strâns între ea și cama servo-ului
      translate([cx + tube_w/2 - 1, ty - 4, servo_z - 12]) cube([WET - (cx + tube_w/2 - 1) + 0.01, 12, 24]);
      // --- uscat: distanțiere Uno și raftul ESP32 ---
      for (h = uno_holes) translate([uno[0] + 68.6 - h[0], 0, uno[1] + 53.3 - h[1]]) rotate([-90,0,0]) cylinder(d=6, h=wall + standoff);
      translate([X0, 0, shelf_z]) cube([W - X0 - wall, 48, 2.5]);
      for (x = [X0 + 10, W - 14]) translate([x, 30, shelf_z - 12]) cube([4, 18, 12]);   // proptele
    }
    // 2 × 2 găuri pentru prinderile de stativ (șurub M3 din interior)
    for (z = [36, 156], dx = [-12, 12]) translate([W/2 + dx, -1, z + 12]) rotate([-90,0,0]) cylinder(d=3.4, h=wall + 2);
    // găuri pentru șuruburi în stâlpi
    for (b = bosses) translate([b[0], D - lid - 15, b[1]]) rotate([-90,0,0]) cylinder(d=2.6, h=16);
    // camera de picurare: locaș cilindric (prinde camera pe ~60 % din cerc)
    translate([cx, ty, ch_z[0] - 1]) cylinder(d=ch_d + 1, h=ch_z[1] - ch_z[0] + 2);
    translate([cx, ty, ch_z[0] - 30]) cylinder(d=tube_w + 2, h=40);
    // tunelul LED | LDR la senzorul de picături și la senzorul de aer
    for (z = [drop_z, air_z]) translate([0, ty, z]) rotate([0,90,0]) cylinder(d=5.2, h=WET);
    // canalul tubului prin aer și ghidaje (se apasă din față)
    translate([cx, ty, 15]) cylinder(d=tube_w + 0.5, h=100);
    translate([cx - (tube_w - 0.4)/2, ty, 15]) cube([tube_w - 0.4, 20, 100]);
    // nicovala: șanț de 1 mm care ține tubul pe axă
    translate([cx, ty, servo_z - 20]) cylinder(d=tube_w + 0.4, h=40);
    // servo: corpul trece prin placă, urechile se înșurubează pe ea
    translate([sx - shaft_off - tol/2, wall - 0.01, servo_z - sg[2]/2 - tol/2]) cube([sg[0] + tol, sg_tab_h + 2, sg[2] + tol]);
    for (s = [-1, 1]) translate([sx - shaft_off + sg[0]/2 + s*(sg_tab_span/2 - 2.3), wall + sg_tab_h - 4, servo_z]) rotate([-90,0,0]) cylinder(d=1.8, h=5);
    // fantele U pentru tub, sus (10) și jos (8), deschise spre față
    translate([cx - 5, ty - 5, H - wall - 1]) cube([10, D, wall + 2]);
    translate([cx - 4, ty - 4, -1]) cube([8, D, wall + 2]);
    // gaura de scurgere în colț
    translate([12, 45, -1]) cylinder(d=4, h=wall + 2);
    // gaura pentru fire prin peretele anti-stropi (sus, lângă spate; se sigilează cu silicon cald)
    translate([WET - 1, 10, H - 96]) rotate([0,90,0]) cylinder(d=5, h=split + 2);
    // peretele drept: USB-B și mufa Uno, USB-C ESP32
    translate([W - wall - 1, wall + standoff - 1, uno[1] + 53.3 - 43.7 - 1]) cube([wall + 2, 14, 14]);
    translate([W - wall - 1, wall + standoff - 1, uno[1] + 53.3 - 12.3 - 1]) cube([wall + 2, 13, 11]);
    translate([W - wall - 1, 14, shelf_z + 2.5]) cube([wall + 2, 34, 9]);
    // aerisire compartiment uscat (jos și sus)
    for (i = [0:4]) { translate([X0 + 10 + i*8, 20, -1]) cube([3, 40, wall + 2]); translate([X0 + 10 + i*8, 20, H - wall - 1]) cube([3, 40, wall + 2]); }
  }
}

module placa_fata(x0, x1, z0, z1) {        // ușa / capacul: placă + buză care intră în compartiment
  difference() {
    union() {
      translate([x0, D - lid, z0]) cube([x1 - x0, lid, z1 - z0]);
      translate([x0 + wall + tol, D - lid - 3, z0 + wall + tol]) difference() {
        cube([x1 - x0 - 2*wall - 2*tol, 3.01, z1 - z0 - 2*wall - 2*tol]);
        translate([1.6, -1, 1.6]) cube([x1 - x0 - 2*wall - 2*tol - 3.2, 5, z1 - z0 - 2*wall - 2*tol - 3.2]);
      }
    }
    for (b = bosses) if (b[0] > x0 && b[0] < x1) translate([b[0], D - lid - 4, b[1]]) rotate([-90,0,0]) cylinder(d=3.4, h=lid + 6);
    // colțurile buzei lângă stâlpi
    for (b = bosses) if (b[0] > x0 && b[0] < x1) translate([b[0], D - lid - 4, b[1]]) rotate([-90,0,0]) cylinder(d=8, h=4.01);
  }
}

module usa_umed() {
  difference() {
    placa_fata(0, WET + split/2, 0, H);
    translate([cx - 5, D - lid - 4, H - wall - 2]) cube([10, lid + 6, wall + 3]);   // fantele tubului
    translate([cx - 4, D - lid - 4, -1]) cube([8, lid + 6, wall + 3]);
  }
}

module capac_uscat() {
  difference() {
    placa_fata(WET + split/2, W, 0, H);
    translate([lcd_c[0] - lcd_win[0]/2, D - lid - 4, lcd_c[1] - lcd_win[1]/2]) cube([lcd_win[0], lid + 6, lcd_win[1]]);
    for (a = [-1, 1], b = [-1, 1]) translate([lcd_c[0] + a*lcd_holes[0]/2, D - lid - 4, lcd_c[1] + b*lcd_holes[1]/2]) rotate([-90,0,0]) cylinder(d=3.3, h=lid + 6);
    translate([joy_c[0], D - lid - 4, joy_c[1]]) rotate([-90,0,0]) cylinder(d=joy_d, h=lid + 6);
    for (l = leds) translate([l[0], D - lid - 4, l[1]]) rotate([-90,0,0]) cylinder(d=5.2, h=lid + 6);
    for (i = [-1:1], j = [-1:1]) translate([buz_c[0] + 4*i, D - lid - 4, buz_c[1] + 4*j]) rotate([-90,0,0]) cylinder(d=2, h=lid + 6);
    translate([X0 + 14, D + 0.2, 40]) rotate([90, 0, 0]) linear_extrude(1) text("DripGuard", size=12, font="Liberation Sans:style=Bold");
    translate([X0 + 14, D + 0.2, 26]) rotate([90, 0, 0]) linear_extrude(1) text("debit precis", size=7, font="Liberation Sans");
  }
}

// prinderea pe stativ (se printează de 2 ori): jgheab pentru stâlp + 2 fante de colier, se înșurubează pe spate
module prindere() {
  difference() {
    cube([40, 14, 24]);
    translate([20, -pole_d/2 + 4, -1]) cylinder(d=pole_d, h=26);
    for (dx = [3, 32]) translate([dx, 4, -1]) cube([5, 2.5, 26]);
    for (dx = [-12, 12]) translate([20 + dx, 8, 12]) rotate([-90,0,0]) cylinder(d=2.6, h=7);
  }
}
// cama pe brațul simplu al servo-ului: vârful ajunge la cam_r + tube_w/2 − 1 de ax (tubul strâns la ~1 mm)
module cama() {
  reach = cam_r + tube_w/2 - 1;
  difference() {
    linear_extrude(6) hull() { circle(d=9); translate([reach - 2.5, 0]) circle(d=5); }
    translate([0, 0, -1]) cylinder(d=2.2, h=8);
    translate([0, 0, -1]) linear_extrude(2.8) hull() { circle(d=7.2); translate([15, 0]) circle(d=4.2); }   // locașul brațului
  }
}

// ---- pentru imagini ----
module asamblat(open = 60, fronts = true) {
  color("DimGray") carcasa();
  color("Gray") for (z = [36, 156]) translate([W/2 - 20, -14, z]) prindere();
  if (fronts) { color("SlateGray", 0.9) translate([0, open, 0]) usa_umed();
  color("SteelBlue", 0.9) translate([0, open, 0]) capac_uscat(); }
  color("LightCyan", 0.55) translate([cx, ty, ch_z[0] + 2]) cylinder(d=ch_d, h=ch_z[1] - ch_z[0] - 4);
  color("LightCyan", 0.8) translate([cx, ty, -20]) cylinder(d=tube_w, h=ch_z[0] + 20);
  color("LightCyan", 0.8) translate([cx, ty, ch_z[1]]) cylinder(d=tube_w, h=40);
  color("RoyalBlue") translate([sx - shaft_off, wall, servo_z - sg[2]/2]) cube([sg[0], sg[1], sg[2]]);
  color("Orange") translate([sx, wall + sg[1] + 2.5, servo_z]) rotate([-90, 0, 0]) rotate([0, 0, 0]) cama();
  color("Teal") translate([uno[0], wall + standoff, uno[1]]) cube([68.6, 1.6, 53.3]);
  color("Peru") translate([X0 + 20, 20, shelf_z + 2.5]) cube([69, 28, 1.6]);
  color("YellowGreen") translate([lcd_c[0] - 40, D - lid - 14, lcd_c[1] - 18]) cube([80, 1.6, 36]);
}

// Modelul e desenat cu X spre dreapta privit din SPATE; oglindim ca, privit din FAȚĂ, partea umedă să fie în STÂNGA (ca în desen).
module fata(m = true) { if (m) translate([W, 0, 0]) mirror([1, 0, 0]) children(); else children(); }
if (PART == "carcasa") translate([0, 0, 0]) rotate([90, 0, 0]) translate([0, 0, -H]) fata() carcasa();   // spatele pe pat
else if (PART == "prindere") prindere();
else if (PART == "usa_umed") translate([0, 0, D]) rotate([-90, 0, 0]) fata() usa_umed();      // fața pe pat
else if (PART == "capac_uscat") translate([0, 0, D]) rotate([-90, 0, 0]) fata() capac_uscat();
else if (PART == "cama") cama();
else if (PART == "asamblat") fata() asamblat();
else if (PART == "interior") fata() asamblat(0, false);
else fata() asamblat(0);

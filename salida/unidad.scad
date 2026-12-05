// Generado por planos.py — unidades en metros. Frente en y=0 (pasillo/pasarela), medianera en y=D.
$fn = 36;
// unidad_tipo(corte, equipo, techo): corte = muros cortados a 1.50 m para ver el interior

// ------------------------------------------------------------ equipamiento (m)
module caja(p, s, col) { color(col) translate(p) cube(s); }
module ducha(x,y)   { caja([x,y,0],[0.80,0.90,0.04],"#dddddd");
                      color("#bfe3ff",0.4) translate([x+0.80,y,0.04]) cube([0.01,0.90,1.90]);
                      caja([x+0.35,y+0.02,1.90],[0.10,0.10,0.02],"#999"); }
module inodoro(x,y) { color("white") { translate([x+0.42,y+0.20,0]) cylinder(h=0.42,r=0.19);
                      translate([x,y,0]) cube([0.20,0.40,0.80]); } }
module lavatorio(x,y){ color("white") { translate([x+0.25,y+0.25,0]) cylinder(h=0.80,r=0.07);
                      translate([x,y,0.78]) cube([0.50,0.42,0.10]); } }
module termo(x,y)   { color("white") translate([x,y,1.75]) rotate([0,90,0]) cylinder(h=0.60,r=0.20); }
module lavarropas(x,y){ caja([x,y,0],[0.60,0.58,0.85],"#f4f4f4");
                      color("#444") translate([x+0.30,y+0.585,0.45]) rotate([-90,0,0]) cylinder(h=0.01,r=0.19); }
module mesada(x0,x1,y,alta){ caja([x0,y,0],[x1-x0,0.60,0.86],"#c7b299");
                      caja([x0,y,0.86],[x1-x0,0.62,0.04],"#3d3d3d");
                      if (alta) caja([x0,y,1.55],[x1-x0,0.35,0.60],"#c7b299"); }
module pileta(x,y)  { color("#d0d0d0") translate([x+0.12,y+0.10,0.87]) cube([0.50,0.40,0.04]);
                      color("#888") translate([x+0.37,y+0.06,0.90]) cylinder(h=0.30,r=0.015); }
module anafe(x,y)   { caja([x+0.08,y+0.06,0.90],[0.62,0.48,0.02],"#111");
                      for (dx=[0.24,0.54]) color("#777") translate([x+dx,y+0.30,0.92]) cylinder(h=0.01,r=0.09); }
module heladera(x,y){ caja([x,y,0],[0.65,0.67,1.75],"#e8e8e8");
                      caja([x+0.56,y+0.675,0.9],[0.02,0.02,0.40],"#777"); }
module mesa(x,y)    { color("#a0703c") { translate([x,y,0.73]) cylinder(h=0.03,r=0.40);
                      translate([x,y,0]) cylinder(h=0.73,r=0.04); } }
module silla(x,y)   { caja([x-0.20,y-0.20,0.44],[0.40,0.40,0.04],"#5b3a1e");
                      for (dx=[-0.18,0.15], dy=[-0.18,0.15]) caja([x+dx,y+dy,0],[0.03,0.03,0.44],"#5b3a1e"); }
module sofa(x,y)    { caja([x,y,0],[0.80,1.60,0.42],"#4a6670");
                      caja([x,y,0.42],[0.22,1.60,0.40],"#3c565f");
                      caja([x,y,0.42],[0.80,0.15,0.22],"#3c565f");
                      caja([x,y+1.45,0.42],[0.80,0.15,0.22],"#3c565f"); }
module ratona(x,y)  { caja([x,y,0.38],[0.50,0.60,0.04],"#a0703c"); caja([x+0.05,y+0.05,0],[0.40,0.50,0.38],"#7a5230"); }
module tv(x,y)      { caja([x,y,0],[0.40,1.20,0.50],"#3b2a1a");
                      caja([x+0.15,y+0.10,0.55],[0.04,1.00,0.58],"#111");
                      caja([x+0.12,y+0.50,0.50],[0.10,0.20,0.05],"#222"); }
module cama(x,y)    { caja([x,y,0],[1.40,1.90,0.30],"#6d4c33");
                      caja([x+0.02,y+0.02,0.30],[1.36,1.86,0.22],"#f5f5f0");
                      caja([x,y+1.86,0],[1.40,0.06,1.00],"#5a3d28");
                      for (dx=[0.15,0.75]) caja([x+dx,y+1.45,0.52],[0.50,0.35,0.10],"white");
                      caja([x+0.02,y+0.02,0.52],[1.36,1.15,0.03],"#c96f4a"); }
module mesaluz(x,y) { caja([x,y,0],[0.40,0.40,0.50],"#7a5230");
                      color("#ffe9a8") translate([x+0.2,y+0.2,0.5]) cylinder(h=0.25,r1=0.08,r2=0.05); }
module ropero(x,y,l,p) { caja([x,y,0],[l,p,2.10],"#c9a97a");   // puertas hacia +y
                      for (k=[1:2]) caja([x+k*l/3-0.005,y+p-0.005,0.05],[0.01,0.02,2.0],"#8a6d45");
                      for (k=[0:2]) caja([x+(k+0.5)*l/3-0.06,y+p,1.0],[0.02,0.02,0.20],"#555"); }
module cama_izq(x,y) { translate([x+1.90,y,0]) rotate([0,0,90]) cama(0,0); }   // cabecera contra x
module sofa_der(x,y,l) { translate([x+0.85,y,0]) mirror([1,0,0]) {               // respaldo contra x+0.85
                      caja([0,0,0],[0.85,l,0.42],"#4a6670");
                      caja([0,0,0.42],[0.22,l,0.42],"#3c565f");
                      caja([0,0,0.42],[0.85,0.15,0.22],"#3c565f");
                      caja([0,l-0.15,0.42],[0.85,0.15,0.22],"#3c565f");
                      for (k=[0:2]) caja([0.24,0.20+k*(l-0.40)/3,0.42],[0.55,(l-0.40)/3-0.03,0.10],"#56747e"); } }
module biblioteca(x,y,p,l,h) { color("#e2d3b8") {
                      caja([x,y,0],[p,0.03,h],"#e2d3b8"); caja([x,y+l-0.03,0],[p,0.03,h],"#e2d3b8");
                      for (z=[0,0.40,0.80,1.20,h-0.03]) caja([x,y,z],[p,l,0.03],"#e2d3b8");
                      caja([x+p/2-0.01,y+0.30,0],[0.02,l-0.60,h],"#cbb894"); }
                      for (k=[0:5]) caja([x+0.04,y+0.06+k*0.07,0.43],[p-0.08,0.05,0.25+0.03*(k%3)],
                                         ["#8e3b2f","#2f5d8e","#d9a441","#3d7a4a","#7d4f9e","#444"][k]);
                      for (k=[0:3]) caja([x+0.04,y+l-0.40+k*0.08,0.03],[p-0.08,0.06,0.30],
                                         ["#2f5d8e","#d9a441","#8e3b2f","#3d7a4a"][k]); }
module tv_pared(x,y) { caja([x,y,0.90],[0.04,1.00,0.58],"#111"); }
module alfombra(x,y,a,b) { caja([x,y,0.005],[a,b,0.01],"#b9a78f"); }
module planta(x,y)  { color("#e0e0e0") translate([x,y,0]) cylinder(h=0.35,r1=0.12,r2=0.16);
                      color("#4f8a3c") translate([x,y,0.65]) sphere(r=0.32); }
module repisa(x,y,l) { caja([x,y,1.30],[l,0.20,0.03],"#c9a97a");
                      caja([x+0.2,y+0.03,1.33],[0.25,0.15,0.20],"#d9a441"); }
module escritorio(x,y,l){ caja([x,y,0.72],[l,0.50,0.04],"#d9c7a7");
                      caja([x,y,0],[0.04,0.50,0.72],"#999"); caja([x+l-0.04,y,0],[0.04,0.50,0.72],"#999");
                      caja([x+l/2-0.25,y+0.30,0.76],[0.50,0.02,0.32],"#111"); }
module inodoro_f(x,y) { color("white") { translate([x,y,0]) cube([0.40,0.20,0.80]);      // mochila contra fachada
                      translate([x+0.20,y+0.42,0]) cylinder(h=0.42,r=0.19); } }
module lavatorio_o(x1,y) { color("white") { translate([x1-0.20,y+0.22,0]) cylinder(h=0.80,r=0.07);
                      translate([x1-0.42,y,0.78]) cube([0.42,0.44,0.10]); } }  // contra el tabique en x1
module termo_v(x,y) { color("white") translate([x,y,1.15]) cylinder(h=0.80,r=0.18); }
module registro(x0,x1) { caja([x0,-0.02,0.10],[x1-x0,0.03,2.30],"#8c8c8c");
                      for (z=[0.5,1.2,1.9]) caja([x0+0.04,-0.04,z],[x1-x0-0.08,0.02,0.03],"#6e6e6e"); }
module tablero(x,y,z) { caja([x,y-0.15,z-0.20],[0.06,0.30,0.40],"#f0f0f0");
                      caja([x+0.06,y-0.12,z-0.05],[0.005,0.24,0.10],"#333"); }
module split(x,y,z) { caja([x,y,z],[0.90,0.22,0.30],"white"); }
module ventilador(x,y,h){ color("#eeeeee") { translate([x,y,h-0.35]) cylinder(h=0.35,r=0.02);
                      translate([x,y,h-0.40]) cylinder(h=0.10,r=0.10);
                      for (a=[0,120,240]) translate([x,y,h-0.36]) rotate([0,0,a]) cube([0.55,0.12,0.01]); } }

module muros(hc) {
  intersection() {
    color("#555555") translate([-1,-1,-1]) cube([8.55,7.0,hc + 1]);
    union() {
      color("#f3efe6") difference() {
        union() {
          translate([0.000,0.000,0.000]) cube([0.550,0.150,2.600]);
          translate([1.150,0.000,0.000]) cube([0.230,0.150,2.600]);
          translate([1.720,0.000,0.000]) cube([0.280,0.150,2.600]);
          translate([2.900,0.000,0.000]) cube([0.900,0.150,2.600]);
          translate([5.300,0.000,0.000]) cube([0.830,0.150,2.600]);
          translate([6.370,0.000,0.000]) cube([0.180,0.150,2.600]);
          translate([0.000,4.850,0.000]) cube([6.550,0.150,2.600]);
          translate([0.000,0.150,0.000]) cube([0.150,4.700,2.600]);
          translate([6.400,0.150,0.000]) cube([0.150,4.700,2.600]);
        }
        translate([0.550,-0.010,1.600]) cube([0.600,0.170,0.500]);
        translate([1.380,-0.010,0.100]) cube([0.340,0.170,2.300]);
        translate([2.000,-0.010,0.000]) cube([0.900,0.170,2.100]);
        translate([3.800,-0.010,1.100]) cube([1.500,0.170,1.000]);
        translate([6.130,-0.010,0.100]) cube([0.240,0.170,2.300]);
      }
      color("#ffffff") difference() {
        union() {
          translate([1.750,0.150,0.000]) cube([0.100,1.100,2.600]);
          translate([1.750,1.950,0.000]) cube([0.100,0.200,2.600]);
          translate([0.150,2.050,0.000]) cube([1.700,0.100,2.600]);
          translate([1.300,0.150,0.000]) cube([0.050,0.350,2.600]);
          translate([1.300,0.450,0.000]) cube([0.450,0.050,2.600]);
          translate([6.050,0.150,0.000]) cube([0.050,0.350,2.600]);
          translate([6.050,0.450,0.000]) cube([0.350,0.050,2.600]);
        }
        translate([1.650,1.250,0.000]) cube([0.210,0.700,2.050]);
      }
      color("#8fc1ec", 0.5) translate([0.550,0.065,1.600]) cube([0.600,0.020,0.500]);
      color("#444444") translate([0.550,-0.020,1.560]) cube([0.600,0.190,0.040]);
      registro(1.380,1.720);
      color("#8fc1ec", 0.5) translate([3.800,0.065,1.100]) cube([1.500,0.020,1.000]);
      color("#444444") translate([3.800,-0.020,1.060]) cube([1.500,0.190,0.040]);
      registro(6.130,6.370);
      color("#d9c7a7") translate([1.850,1.910,0.000]) cube([0.700,0.040,2.000]);
      color("#8b5a2b") translate([2.860,0.150,0.000]) cube([0.040,0.900,2.050]);
    }
  }
}
module equipo(alto, muebles=true) {
  // --- lo que se entrega: artefactos, ducha eléctrica, mesada con bacha, tablero, ventiladores
  ducha(0.15,1.15); inodoro_f(0.90,0.15); lavatorio_o(1.75,0.78);
  mesada(4.30,6.05,0.15,false); pileta(4.30,0.15);
  tablero(1.85,0.5,1.65);
  caja([0.15,1.52,1.95],[0.12,0.16,0.22],"white");   // ducha eléctrica
  if (alto) { ventilador(4.6,3.3,2.6); ventilador(1.1,3.9,2.6); }
  // --- lo que pone el inquilino
  if (muebles) {
  heladera(3.00,0.15); lavarropas(3.67,0.15); anafe(5.40,0.15);
  mesa(4.55,1.95); silla(3.85,1.95); silla(5.25,1.95);
  alfombra(3.45,3.05,2.0,1.65); sofa_der(5.55,2.95,1.80); ratona(4.35,3.45); planta(5.10,4.55);
  biblioteca(2.80,3.15,0.35,1.70,1.80); tv_pared(3.15,3.50);
  ropero(0.15,2.15,1.70,0.60); cama_izq(0.15,3.4499999999999997); repisa(0.40,4.6499999999999995,1.40);
  if (alto) split(2.00,0.15,2.22);
  }
}
module unidad_tipo(corte=false, equipo=true, techo=true, muebles=true) {
  color("#9e9e9e") translate([0,0,-0.10]) cube([6.55,5.0,0.10]);
  color("#d8c6a3") translate([0.15,0.15,0]) cube([6.249999999999999,4.699999999999999,0.01]);
  muros(corte ? 1.50 : 2.6);
  if (equipo) intersection() { equipo(!corte, muebles); color("#555555") translate([-1,-1,-1]) cube([8.55,7.0,(corte ? 1.85 : 9) + 1]); }
  if (techo) color("#a9a9a9") translate([0,0,2.6]) cube([6.55,5.0,0.2]);
}

corte = true; equipo = true; techo = false; muebles = true;  // muebles=false: como se entrega
unidad_tipo(corte, equipo, techo, muebles);

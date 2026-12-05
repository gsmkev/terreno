// Generado por planos.py — unidades en metros
module casa() {
  color("#bbbbbb") translate([0,0,-0.10]) cube([5.0,6.0,0.10]); // contrapiso
  color("#c96f4a") difference() {
    union() {
      translate([0.000,0.000,0.000]) cube([5.000,0.150,2.600]);
      translate([0.000,5.850,0.000]) cube([5.000,0.150,2.600]);
      translate([0.000,0.150,0.000]) cube([0.150,5.700,2.600]);
      translate([4.850,0.150,0.000]) cube([0.150,5.700,2.600]);
    }
    translate([0.590,-0.010,0.000]) cube([0.920,0.170,2.100]);
    translate([2.390,-0.010,1.000]) cube([1.520,0.170,1.100]);
    translate([-0.010,2.490,1.000]) cube([0.170,1.220,1.100]);
    translate([0.790,5.840,1.500]) cube([1.020,0.170,0.600]);
    translate([3.690,5.840,1.800]) cube([0.520,0.170,0.400]);
  }
  color("#e0d6c8") difference() {
    union() {
      translate([3.250,3.750,0.000]) cube([0.100,2.100,2.600]);
      translate([3.250,3.750,0.000]) cube([0.200,0.100,2.600]);
      translate([4.150,3.750,0.000]) cube([0.700,0.100,2.600]);
    }
    translate([3.450,3.740,0.000]) cube([0.700,0.120,2.000]);
  }
  // techo de chapa a un agua (pendiente hacia el fondo), alero 0.4 m
  color("#7a8a99", 0.85) translate([-0.4,-0.4,2.85]) rotate([-atan(0.25/6.0),0,0]) cube([5.8,6.8,0.05]);
}

casa();

// Generado por planos.py — conjunto en el lote. etapa = 1 (solo planta baja) o 2 (con planta alta)
use <unidad.scad>
$fn = 24;
etapa = 2;
color("#a9d18e") translate([0,0,-0.16]) linear_extrude(0.02) polygon([[0.0, 0.0], [48.606, 0.0], [53.436, 13.941], [7.539, 13.543], [0.0, 0.0]]);
color("#cfcfcf") translate([0,0,-0.14]) linear_extrude(0.03) polygon([[2.783, 5.0], [4.756, 8.543], [42.42, 8.543], [42.42, 5.0], [2.783, 5.0]]);
translate([6.220,5.000,0.00]) mirror([0,1,0]) unidad_tipo(false, false, true);
if (etapa == 2) translate([6.220,5.000,2.80]) mirror([0,1,0]) { unidad_tipo(false, false, false); color("#7f8c99") translate([-0.05,-0.30,2.6]) cube([6.6499999999999995,5.3,0.06]); }
translate([12.620,5.000,0.00]) mirror([0,1,0]) unidad_tipo(false, false, true);
if (etapa == 2) translate([12.620,5.000,2.80]) mirror([0,1,0]) { unidad_tipo(false, false, false); color("#7f8c99") translate([-0.05,-0.30,2.6]) cube([6.6499999999999995,5.3,0.06]); }
translate([19.020,5.000,0.00]) mirror([0,1,0]) unidad_tipo(false, false, true);
if (etapa == 2) translate([19.020,5.000,2.80]) mirror([0,1,0]) { unidad_tipo(false, false, false); color("#7f8c99") translate([-0.05,-0.30,2.6]) cube([6.6499999999999995,5.3,0.06]); }
translate([25.420,5.000,0.00]) mirror([0,1,0]) unidad_tipo(false, false, true);
if (etapa == 2) translate([25.420,5.000,2.80]) mirror([0,1,0]) { unidad_tipo(false, false, false); color("#7f8c99") translate([-0.05,-0.30,2.6]) cube([6.6499999999999995,5.3,0.06]); }
translate([31.820,5.000,0.00]) mirror([0,1,0]) unidad_tipo(false, false, true);
if (etapa == 2) translate([31.820,5.000,2.80]) mirror([0,1,0]) { unidad_tipo(false, false, false); color("#7f8c99") translate([-0.05,-0.30,2.6]) cube([6.6499999999999995,5.3,0.06]); }
translate([10.540,8.543,0.00]) unidad_tipo(false, false, true);
if (etapa == 2) translate([10.540,8.543,2.80]) { unidad_tipo(false, false, false); color("#7f8c99") translate([-0.05,-0.30,2.6]) cube([6.6499999999999995,5.3,0.06]); }
translate([16.940,8.543,0.00]) unidad_tipo(false, false, true);
if (etapa == 2) translate([16.940,8.543,2.80]) { unidad_tipo(false, false, false); color("#7f8c99") translate([-0.05,-0.30,2.6]) cube([6.6499999999999995,5.3,0.06]); }
translate([23.340,8.543,0.00]) unidad_tipo(false, false, true);
if (etapa == 2) translate([23.340,8.543,2.80]) { unidad_tipo(false, false, false); color("#7f8c99") translate([-0.05,-0.30,2.6]) cube([6.6499999999999995,5.3,0.06]); }
translate([29.740,8.543,0.00]) unidad_tipo(false, false, true);
if (etapa == 2) translate([29.740,8.543,2.80]) { unidad_tipo(false, false, false); color("#7f8c99") translate([-0.05,-0.30,2.6]) cube([6.6499999999999995,5.3,0.06]); }
translate([36.140,8.543,0.00]) unidad_tipo(false, false, true);
if (etapa == 2) translate([36.140,8.543,2.80]) { unidad_tipo(false, false, false); color("#7f8c99") translate([-0.05,-0.30,2.6]) cube([6.6499999999999995,5.3,0.06]); }
translate([42.540,8.543,0.00]) unidad_tipo(false, false, true);
if (etapa == 2) translate([42.540,8.543,2.80]) { unidad_tipo(false, false, false); color("#7f8c99") translate([-0.05,-0.30,2.6]) cube([6.6499999999999995,5.3,0.06]); }
color("#9aa5b1") translate([6.220,5.000,2.600]) cube([32.150,1.000,0.200]);
color("#9aa5b1") translate([10.540,7.543,2.600]) cube([38.550,1.000,0.200]);
if (etapa == 2) {
  color("#2c3e50") translate([6.220,5.980,3.750]) cube([32.150,0.040,0.050]);
  color("#2c3e50") translate([6.220,5.980,2.800]) cube([0.040,0.040,0.950]);
  color("#2c3e50") translate([7.720,5.980,2.800]) cube([0.040,0.040,0.950]);
  color("#2c3e50") translate([9.220,5.980,2.800]) cube([0.040,0.040,0.950]);
  color("#2c3e50") translate([10.720,5.980,2.800]) cube([0.040,0.040,0.950]);
  color("#2c3e50") translate([12.220,5.980,2.800]) cube([0.040,0.040,0.950]);
  color("#2c3e50") translate([13.720,5.980,2.800]) cube([0.040,0.040,0.950]);
  color("#2c3e50") translate([15.220,5.980,2.800]) cube([0.040,0.040,0.950]);
  color("#2c3e50") translate([16.720,5.980,2.800]) cube([0.040,0.040,0.950]);
  color("#2c3e50") translate([18.220,5.980,2.800]) cube([0.040,0.040,0.950]);
  color("#2c3e50") translate([19.720,5.980,2.800]) cube([0.040,0.040,0.950]);
  color("#2c3e50") translate([21.220,5.980,2.800]) cube([0.040,0.040,0.950]);
  color("#2c3e50") translate([22.720,5.980,2.800]) cube([0.040,0.040,0.950]);
  color("#2c3e50") translate([24.220,5.980,2.800]) cube([0.040,0.040,0.950]);
  color("#2c3e50") translate([25.720,5.980,2.800]) cube([0.040,0.040,0.950]);
  color("#2c3e50") translate([27.220,5.980,2.800]) cube([0.040,0.040,0.950]);
  color("#2c3e50") translate([28.720,5.980,2.800]) cube([0.040,0.040,0.950]);
  color("#2c3e50") translate([30.220,5.980,2.800]) cube([0.040,0.040,0.950]);
  color("#2c3e50") translate([31.720,5.980,2.800]) cube([0.040,0.040,0.950]);
  color("#2c3e50") translate([33.220,5.980,2.800]) cube([0.040,0.040,0.950]);
  color("#2c3e50") translate([34.720,5.980,2.800]) cube([0.040,0.040,0.950]);
  color("#2c3e50") translate([36.220,5.980,2.800]) cube([0.040,0.040,0.950]);
  color("#2c3e50") translate([37.720,5.980,2.800]) cube([0.040,0.040,0.950]);
  color("#2c3e50") translate([38.330,5.980,2.800]) cube([0.040,0.040,0.950]);
  color("#2c3e50") translate([10.540,7.523,3.750]) cube([38.550,0.040,0.050]);
  color("#2c3e50") translate([10.540,7.523,2.800]) cube([0.040,0.040,0.950]);
  color("#2c3e50") translate([12.040,7.523,2.800]) cube([0.040,0.040,0.950]);
  color("#2c3e50") translate([13.540,7.523,2.800]) cube([0.040,0.040,0.950]);
  color("#2c3e50") translate([15.040,7.523,2.800]) cube([0.040,0.040,0.950]);
  color("#2c3e50") translate([16.540,7.523,2.800]) cube([0.040,0.040,0.950]);
  color("#2c3e50") translate([18.040,7.523,2.800]) cube([0.040,0.040,0.950]);
  color("#2c3e50") translate([19.540,7.523,2.800]) cube([0.040,0.040,0.950]);
  color("#2c3e50") translate([21.040,7.523,2.800]) cube([0.040,0.040,0.950]);
  color("#2c3e50") translate([22.540,7.523,2.800]) cube([0.040,0.040,0.950]);
  color("#2c3e50") translate([24.040,7.523,2.800]) cube([0.040,0.040,0.950]);
  color("#2c3e50") translate([25.540,7.523,2.800]) cube([0.040,0.040,0.950]);
  color("#2c3e50") translate([27.040,7.523,2.800]) cube([0.040,0.040,0.950]);
  color("#2c3e50") translate([28.540,7.523,2.800]) cube([0.040,0.040,0.950]);
  color("#2c3e50") translate([30.040,7.523,2.800]) cube([0.040,0.040,0.950]);
  color("#2c3e50") translate([31.540,7.523,2.800]) cube([0.040,0.040,0.950]);
  color("#2c3e50") translate([33.040,7.523,2.800]) cube([0.040,0.040,0.950]);
  color("#2c3e50") translate([34.540,7.523,2.800]) cube([0.040,0.040,0.950]);
  color("#2c3e50") translate([36.040,7.523,2.800]) cube([0.040,0.040,0.950]);
  color("#2c3e50") translate([37.540,7.523,2.800]) cube([0.040,0.040,0.950]);
  color("#2c3e50") translate([39.040,7.523,2.800]) cube([0.040,0.040,0.950]);
  color("#2c3e50") translate([40.540,7.523,2.800]) cube([0.040,0.040,0.950]);
  color("#2c3e50") translate([42.040,7.523,2.800]) cube([0.040,0.040,0.950]);
  color("#2c3e50") translate([43.540,7.523,2.800]) cube([0.040,0.040,0.950]);
  color("#2c3e50") translate([45.040,7.523,2.800]) cube([0.040,0.040,0.950]);
  color("#2c3e50") translate([46.540,7.523,2.800]) cube([0.040,0.040,0.950]);
  color("#2c3e50") translate([48.040,7.523,2.800]) cube([0.040,0.040,0.950]);
  color("#2c3e50") translate([49.050,7.523,2.800]) cube([0.040,0.040,0.950]);
  color("#c8a27a") translate([7.490,6.271,0.125]) cube([0.270,1.000,0.050]);
  color("#c8a27a") translate([7.760,6.271,0.300]) cube([0.270,1.000,0.050]);
  color("#c8a27a") translate([8.030,6.271,0.475]) cube([0.270,1.000,0.050]);
  color("#c8a27a") translate([8.300,6.271,0.650]) cube([0.270,1.000,0.050]);
  color("#c8a27a") translate([8.570,6.271,0.825]) cube([0.270,1.000,0.050]);
  color("#c8a27a") translate([8.840,6.271,1.000]) cube([0.270,1.000,0.050]);
  color("#c8a27a") translate([9.110,6.271,1.175]) cube([0.270,1.000,0.050]);
  color("#c8a27a") translate([9.380,6.271,1.350]) cube([0.270,1.000,0.050]);
  color("#c8a27a") translate([9.650,6.271,1.525]) cube([0.270,1.000,0.050]);
  color("#c8a27a") translate([9.920,6.271,1.700]) cube([0.270,1.000,0.050]);
  color("#c8a27a") translate([10.190,6.271,1.875]) cube([0.270,1.000,0.050]);
  color("#c8a27a") translate([10.460,6.271,2.050]) cube([0.270,1.000,0.050]);
  color("#c8a27a") translate([10.730,6.271,2.225]) cube([0.270,1.000,0.050]);
  color("#c8a27a") translate([11.000,6.271,2.400]) cube([0.270,1.000,0.050]);
  color("#c8a27a") translate([11.270,6.271,2.575]) cube([0.270,1.000,0.050]);
  color("#2c3e50") translate([7.490,6.271,0.000]) rotate([0,-34.658,0]) cube([4.924,0.05,0.12]);
  color("#2c3e50") translate([7.490,7.221,0.000]) rotate([0,-34.658,0]) cube([4.924,0.05,0.12]);
  color("#9aa5b1") translate([11.540,6.000,2.600]) cube([1.200,1.543,0.200]);
  color("#c8a27a") translate([38.370,6.271,2.575]) cube([0.270,1.000,0.050]);
  color("#c8a27a") translate([38.640,6.271,2.400]) cube([0.270,1.000,0.050]);
  color("#c8a27a") translate([38.910,6.271,2.225]) cube([0.270,1.000,0.050]);
  color("#c8a27a") translate([39.180,6.271,2.050]) cube([0.270,1.000,0.050]);
  color("#c8a27a") translate([39.450,6.271,1.875]) cube([0.270,1.000,0.050]);
  color("#c8a27a") translate([39.720,6.271,1.700]) cube([0.270,1.000,0.050]);
  color("#c8a27a") translate([39.990,6.271,1.525]) cube([0.270,1.000,0.050]);
  color("#c8a27a") translate([40.260,6.271,1.350]) cube([0.270,1.000,0.050]);
  color("#c8a27a") translate([40.530,6.271,1.175]) cube([0.270,1.000,0.050]);
  color("#c8a27a") translate([40.800,6.271,1.000]) cube([0.270,1.000,0.050]);
  color("#c8a27a") translate([41.070,6.271,0.825]) cube([0.270,1.000,0.050]);
  color("#c8a27a") translate([41.340,6.271,0.650]) cube([0.270,1.000,0.050]);
  color("#c8a27a") translate([41.610,6.271,0.475]) cube([0.270,1.000,0.050]);
  color("#c8a27a") translate([41.880,6.271,0.300]) cube([0.270,1.000,0.050]);
  color("#c8a27a") translate([42.150,6.271,0.125]) cube([0.270,1.000,0.050]);
  color("#2c3e50") translate([38.370,6.271,2.800]) rotate([0,34.658,0]) cube([4.924,0.05,0.12]);
  color("#2c3e50") translate([38.370,7.221,2.800]) rotate([0,34.658,0]) cube([4.924,0.05,0.12]);
  color("#9aa5b1") translate([37.170,6.000,2.600]) cube([1.200,1.543,0.200]);
}

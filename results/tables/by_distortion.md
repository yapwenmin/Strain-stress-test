MAE by dominant distortion within each strain bin, kcal/mol, against DLPNO-CCSD(T)/CBS.

| Strain (kcal/mol) | Dataset | Distortion | n | AIMNet2 | MACE-OFF23 (M) | ANI-2x | GFN2-xTB | MMFF94 | UFF |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0-5 | TorsionNet-500 | Bond stretch | 12 | 0.09 | 0.03 | 0.28 | 0.28 | 0.16 | 0.74 |
| 0-5 | TorsionNet-500 | Angle bend | 914 | 0.28 | 0.21 | 0.76 | 0.59 | 1.33 | 2.77 |
| 0-5 | TorsionNet-500 | Dihedral rotation | 8096 | 0.34 | 0.22 | 0.81 | 0.71 | 1.80 | 2.57 |
| 0-5 | TorsionNet-500 | Ring deformation | 638 | 0.38 | 0.30 | 0.87 | 0.67 | 1.96 | 2.54 |
| 5-15 | TorsionNet-500 | Bond stretch | 1 (thin) | 0.15 | 0.12 | 0.63 | 2.28 | 1.03 | 3.84 |
| 5-15 | TorsionNet-500 | Angle bend | 210 | 0.70 | 0.43 | 1.47 | 1.53 | 4.10 | 8.89 |
| 5-15 | TorsionNet-500 | Dihedral rotation | 1358 | 0.54 | 0.41 | 1.46 | 1.22 | 4.35 | 9.49 |
| 5-15 | TorsionNet-500 | Ring deformation | 246 | 0.72 | 0.53 | 1.32 | 1.62 | 4.42 | 7.21 |
| 15-30 | TorsionNet-500 | Dihedral rotation | 10 | 0.56 | 0.21 | 1.50 | 1.77 | 2.34 | 30.4 |
| 15-30 | TorsionNet-500 | Ring deformation | 15 | 0.51 | 0.77 | 3.38 | 1.86 | 7.78 | 57.2 |
| 0-5 | Wiggle150 | Bond stretch | 1 (thin) | 0.71 | 0.36 | 0.61 | 0.10 | 0.01 | 1.94 |
| 0-5 | Wiggle150 | Dihedral rotation | 1 (thin) | 1.68 | 0.07 | 0.80 | 0.28 | 0.41 | 34.6 |
| 30-75 | Wiggle150 | Angle bend | 9 (thin) | 1.35 | 1.12 | 3.48 | 11.1 | 9.51 | 31.7 |
| 30-75 | Wiggle150 | Ring deformation | 2 (thin) | 1.63 | 1.36 | 5.89 | 11.9 | 4.22 | 15.8 |
| 75-100 | Wiggle150 | Bond stretch | 4 (thin) | 1.27 | 2.60 | 5.77 | 14.4 | 8.44 | 22.1 |
| 75-100 | Wiggle150 | Angle bend | 35 | 2.10 | 1.69 | 3.63 | 13.6 | 11.8 | 46.9 |
| 75-100 | Wiggle150 | Ring deformation | 10 | 2.05 | 1.08 | 5.31 | 12.9 | 5.12 | 12.5 |
| 100-125 | Wiggle150 | Bond stretch | 2 (thin) | 6.60 | 2.46 | 5.67 | 14.0 | 5.26 | 33.9 |
| 100-125 | Wiggle150 | Angle bend | 52 | 2.08 | 1.95 | 5.03 | 14.6 | 15.4 | 65.9 |
| 100-125 | Wiggle150 | Ring deformation | 4 (thin) | 3.19 | 0.65 | 5.29 | 19.0 | 12.8 | 19.0 |
| >125 | Wiggle150 | Bond stretch | 1 (thin) | 0.89 | 0.60 | 8.21 | 14.5 | 14.1 | 103.0 |
| >125 | Wiggle150 | Angle bend | 24 | 2.28 | 2.41 | 3.62 | 17.2 | 16.1 | 104.5 |
| >125 | Wiggle150 | Ring deformation | 5 (thin) | 2.61 | 1.98 | 4.82 | 22.4 | 6.32 | 29.6 |

Does distortion type explain absolute error beyond strain size? Wiggle150 conformers above 30 kcal/mol, reference DLPNO-CCSD(T)/CBS, one intercept per molecule. Effects are the change in error (kcal/mol) when 10 points of the strain share move from angle bending to that class.

| Method | n | R2, size only | R2, size and type | p (F test) | Bond | Dihedral | Ring |
|:---|---:|---:|---:|---:|---:|---:|---:|
| AIMNet2 | 148 | 0.02 | 0.02 | 0.788 | +0.01 | +0.26 | -0.16 |
| MACE-OFF23 (M) | 148 | 0.14 | 0.16 | 0.348 | +0.02 | -0.03 | -0.32 |
| ANI-2x | 148 | 0.02 | 0.05 | 0.225 | -0.06 | -1.64 | -0.45 |
| GFN2-xTB | 148 | 0.34 | 0.36 | 0.302 | +0.03 | +0.29 | +0.77 |
| MMFF94 | 148 | 0.18 | 0.26 | 0.002 | -3.51 | -1.83 | -3.41 |
| UFF | 148 | 0.14 | 0.20 | 0.011 | +4.74 | -6.18 | -20.78 |

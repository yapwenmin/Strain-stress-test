TorsionNet-500, errors in kcal/mol against DLPNO-CCSD(T)/CBS. MAE with 95% bootstrap interval. Spearman is computed within each molecule and averaged.

| Method | n | MAE | RMSE | Mean signed error | Spearman | Rank |
|:---|---:|---:|---:|---:|---:|---:|
| AIMNet2 | 11500 | 0.37 (0.36 to 0.39) | 0.53 | +0.03 | 0.938 | 2 |
| MACE-OFF23 (M) | 11500 | 0.26 (0.25 to 0.27) | 0.37 | -0.06 | 0.963 | 1 |
| ANI-2x | 11500 | 0.92 (0.86 to 0.97) | 1.34 | +0.12 | 0.844 | 4 |
| GFN2-xTB | 11500 | 0.80 (0.76 to 0.84) | 1.15 | -0.15 | 0.830 | 3 |
| MMFF94 | 11500 | 2.17 (1.99 to 2.37) | 3.68 | +0.68 | 0.704 | 5 |
| UFF | 11500 | 3.71 (3.22 to 4.27) | 7.99 | -1.26 | 0.488 | 6 |

Wiggle150, errors in kcal/mol against DLPNO-CCSD(T)/CBS. MAE with 95% bootstrap interval. Spearman is computed within each molecule and averaged.

| Method | n | MAE | RMSE | Mean signed error | Spearman | Rank |
|:---|---:|---:|---:|---:|---:|---:|
| AIMNet2 | 150 | 2.13 (1.86 to 2.42) | 2.71 | +0.19 | 0.992 | 2 |
| MACE-OFF23 (M) | 150 | 1.80 (1.57 to 2.10) | 2.40 | +1.27 | 0.995 | 1 |
| ANI-2x | 150 | 4.41 (3.94 to 4.90) | 5.41 | +3.82 | 0.984 | 3 |
| GFN2-xTB | 150 | 14.6 (13.9 to 15.3) | 15.2 | -14.60 | 0.983 | 5 |
| MMFF94 | 150 | 12.6 (11.1 to 14.3) | 15.8 | +11.84 | 0.929 | 4 |
| UFF | 150 | 56.9 (48.8 to 66.2) | 82.2 | +53.76 | 0.833 | 6 |

TorsionNet-500 barriers against DLPNO-CCSD(T)/CBS. Barrier errors in kcal/mol, minimum location in degrees on a 15 degree grid.

| Method | Scans | Barrier MAE | Mean signed error | Barriers off by over 1 | Minimum location error | Minimum off by 30 degrees or more |
|:---|---:|---:|---:|---:|---:|---:|
| AIMNet2 | 500 | 0.53 | +0.16 | 13% | 9.4 | 8% |
| MACE-OFF23 (M) | 500 | 0.38 | -0.07 | 5% | 5.1 | 4% |
| ANI-2x | 500 | 1.42 | +0.57 | 54% | 20.2 | 19% |
| GFN2-xTB | 500 | 1.26 | -0.12 | 50% | 17.2 | 17% |
| MMFF94 | 500 | 3.93 | +3.07 | 74% | 27.1 | 31% |
| UFF | 500 | 6.38 | +5.46 | 84% | 52.4 | 51% |

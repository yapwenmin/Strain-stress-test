Rank correlation between a cheap signal and absolute error against DLPNO-CCSD(T)/CBS. The last column holds the reference strain fixed.

| Method | Dataset | Signal | n | Correlation | Correlation at fixed strain |
|:---|---:|---:|---:|---:|---:|
| AIMNet2 | TorsionNet-500 | Ensemble spread | 11500 | 0.38 | 0.21 |
| ANI-2x | TorsionNet-500 | Ensemble spread | 11500 | 0.52 | 0.32 |
| AIMNet2 | Wiggle150 | Ensemble spread | 150 | 0.10 | 0.07 |
| ANI-2x | Wiggle150 | Ensemble spread | 150 | 0.12 | 0.12 |
| AIMNet2 | TorsionNet-500 | Geometric distortion | 11500 | 0.28 | 0.11 |
| MACE-OFF23 (M) | TorsionNet-500 | Geometric distortion | 11500 | 0.29 | 0.08 |
| ANI-2x | TorsionNet-500 | Geometric distortion | 11500 | 0.33 | 0.12 |
| GFN2-xTB | TorsionNet-500 | Geometric distortion | 11500 | 0.36 | 0.17 |
| MMFF94 | TorsionNet-500 | Geometric distortion | 11500 | 0.32 | 0.09 |
| UFF | TorsionNet-500 | Geometric distortion | 11500 | 0.37 | 0.12 |
| AIMNet2 | Wiggle150 | Geometric distortion | 150 | 0.13 | 0.12 |
| MACE-OFF23 (M) | Wiggle150 | Geometric distortion | 150 | 0.40 | 0.40 |
| ANI-2x | Wiggle150 | Geometric distortion | 150 | 0.12 | 0.14 |
| GFN2-xTB | Wiggle150 | Geometric distortion | 150 | 0.25 | -0.22 |
| MMFF94 | Wiggle150 | Geometric distortion | 150 | 0.45 | 0.45 |
| UFF | Wiggle150 | Geometric distortion | 150 | 0.51 | 0.34 |

Routing the conformers with the largest ensemble spread to a slow calculation. MAE in kcal/mol against DLPNO-CCSD(T)/CBS, on the conformers that stay with the fast model. The last column is the reduction if the truly worst conformers were known.

| Method | Dataset | Routed | Spread threshold | MAE before | MAE after | Reduction | Best possible |
|:---|---:|---:|---:|---:|---:|---:|---:|
| AIMNet2 | Wiggle150 | 10% | 1.96 | 2.13 | 2.22 | -4% | 19% |
| AIMNet2 | Wiggle150 | 20% | 1.67 | 2.13 | 2.12 | 1% | 31% |
| AIMNet2 | Wiggle150 | 30% | 1.40 | 2.13 | 2.06 | 3% | 41% |
| ANI-2x | Wiggle150 | 10% | 3.14 | 4.41 | 4.30 | 2% | 15% |
| ANI-2x | Wiggle150 | 20% | 2.68 | 4.41 | 4.17 | 5% | 27% |
| ANI-2x | Wiggle150 | 30% | 2.29 | 4.41 | 4.23 | 4% | 37% |
| AIMNet2 | TorsionNet-500 | 10% | 0.57 | 0.37 | 0.35 | 7% | 25% |
| AIMNet2 | TorsionNet-500 | 20% | 0.45 | 0.37 | 0.33 | 12% | 39% |
| AIMNet2 | TorsionNet-500 | 30% | 0.37 | 0.37 | 0.31 | 16% | 51% |
| ANI-2x | TorsionNet-500 | 10% | 0.99 | 0.92 | 0.82 | 10% | 27% |
| ANI-2x | TorsionNet-500 | 20% | 0.78 | 0.92 | 0.75 | 18% | 43% |
| ANI-2x | TorsionNet-500 | 30% | 0.64 | 0.92 | 0.70 | 24% | 55% |

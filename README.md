# Strain stress test

**On heavily strained molecules, AIMNet2 and MACE-OFF23 stay about 2 kcal/mol from coupled-cluster energies on average. GFN2-xTB underestimates the strain of every one of them, by 14% on average.**

![A bond in a drug-like fragment turns through 360 degrees. Beside it, energy curves from six methods follow or leave the reference curve.](docs/demo.gif)

![Licence: MIT](https://img.shields.io/badge/code-MIT-blue) ![Python 3.12](https://img.shields.io/badge/python-3.12-blue)

Fast machine-learning potentials estimate molecular energies thousands of times faster than accurate quantum chemistry, and they score well on relaxed shapes. Molecules in real problems are often bent, twisted or squeezed. This open benchmark study measures how six methods behave on such shapes: AIMNet2, ANI-2x, MACE-OFF23, GFN2-xTB, MMFF94 and UFF. It breaks the error down by strain level and by type of distortion, and tests whether disagreement inside a model ensemble warns of an unreliable answer.

![Mean absolute error against strain energy for six methods, on logarithmic axes](results/figures/trust_map.svg)

*Mean absolute error against DLPNO-CCSD(T)/CBS. Left of the gap: TorsionNet-500 (9,660, 1,815 and 25 geometries per point). Right: Wiggle150 (11, 49, 58 and 30).*

## Results

Mean absolute error in kcal/mol against DLPNO-CCSD(T)/CBS. Time is the median for one energy of a 30 to 41 atom molecule on a laptop CPU.

| Method | Gentle twists (TorsionNet-500, n = 11,500) | Highly strained (Wiggle150, n = 150) | Wiggle150, published | Time |
| :--- | ---: | ---: | ---: | ---: |
| MACE-OFF23 (medium) | **0.26** | **1.80** | | 457 ms |
| AIMNet2, 4-model ensemble | 0.37 | 2.13 | | 89 ms |
| AIMNet2, single model | | 2.39 | 2.39 | |
| ANI-2x | 0.92 | 4.41 | 4.41 | 40 ms |
| GFN2-xTB | 0.80 | 14.6 | 14.6 | 117 ms |
| MMFF94 | 2.17 | 12.6 | | 1.2 ms |
| UFF | 3.71 | 56.9 | | 0.8 ms |

The published column is from the [Wiggle150 paper](https://doi.org/10.1021/acs.jctc.5c00015). For those three methods, every one of the 150 energies agrees with the published value to within 0.01 kcal/mol.

1. **Error grows more slowly than strain.** Across both datasets, no method's error grows in proportion to strain. UFF is the exception inside Wiggle150, where its error grows faster than strain. ([table](results/tables/growth.md))
2. **Strain changes the ranking.** GFN2-xTB is third on gentle twists and fifth on highly strained shapes, behind MMFF94. It still orders the strained shapes well: its mean rank correlation with the reference is 0.98. ([table](results/tables/overall.md))
3. **Distortion type matters clearly only for MMFF94.** Once strain size is accounted for, it adds a weaker signal for UFF and none that could be detected for the other four. ([table](results/tables/by_distortion.md))
4. **Ensemble disagreement does not flag bad answers on strained shapes.** Its rank correlation with the error on Wiggle150 is 0.10 for AIMNet2 and 0.12 for ANI-2x. On gentle twists it is a modest signal, at 0.38 and 0.52. ([table](results/tables/confidence.md))

## What this adds

[Wiggle150](https://doi.org/10.1021/acs.jctc.5c00015), [MLIPAudit](https://github.com/instadeepai/mlipaudit) and [ml-peg](https://github.com/ddmms/ml-peg) already report average errors for many of these methods. This study splits the error by strain energy and by distortion type, on two datasets with the same reference level of theory. It also tests whether a cheap signal can flag the geometries a model gets wrong.

## Reproduce it

Python 3.12. On Linux or macOS:

```
pip install -r requirements/core.txt && pip install -e . --no-deps
python scripts/setup_envs.py
python scripts/01_fetch_data.py
python scripts/02_run_benchmark.py && python scripts/03_analyse.py
```

On a minimal Debian or Ubuntu, GFN2-xTB also needs the system package `libgomp1`.

On Windows, replace the first line with `conda env create -p .envs/core -f requirements/core-windows.yml`, activate that environment, and run `pip install -e . --no-deps`.

The second command creates a separate environment for each machine-learning potential, because their dependencies conflict. The full run takes a few hours on a laptop CPU and resumes if interrupted.

To open the interactive demo, run `npm ci && npm run dev` in `web/`.

## Methods and data

| Dataset | Geometries | Strain (kcal/mol) |
| :--- | :--- | :--- |
| [TorsionNet-500](https://doi.org/10.1021/acs.jcim.1c01346) | 500 drug-like fragments, 24 angles each | 0 to 22 |
| [Wiggle150](https://doi.org/10.1021/acs.jctc.5c00015) | 3 molecules, 1 relaxed and 50 distorted shapes each | 64 to 172, plus two below 1 |

Every reference energy is DLPNO-CCSD(T)/CBS. All energies are strain energies, relative to a named reference geometry of the same molecule. Sources, licences and possible overlap with training data are in [data/README.md](data/README.md).

## Limitations

- Wiggle150 covers three molecules, so its averages say little about other chemistry.
- There is no reference data between 22 and 64 kcal/mol. The two sides of that gap come from different molecules, so strain is not the only thing that changes across it.
- MACE-OFF23 and AIMNet2 are close on Wiggle150: their 95% intervals overlap (1.57 to 2.10 and 1.86 to 2.42).
- Only neutral molecules made of H, C, N, O, F, S and Cl are covered.
- Distortion type is estimated from generic force constants, not from a quantum-mechanical decomposition. No strained Wiggle150 shape is dominated by dihedral rotation.

## Citation and licence

To cite this study and its datasets, see [CITATION.cff](CITATION.cff). The code is under the [MIT licence](LICENSE). Data derived from Wiggle150 is under CC BY-NC 4.0. MACE-OFF23 weights are under an academic, non-commercial licence and are used here for comparison only.

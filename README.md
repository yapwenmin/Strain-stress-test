# Strain stress test: how far can fast molecular energy methods be trusted on strained shapes?

Fast machine-learning potentials estimate molecular energies thousands of times faster than accurate quantum chemistry, and they score well on relaxed shapes. Molecules in real problems are often bent, twisted or squeezed. This open benchmark study measures how six methods behave on such shapes: AIMNet2, ANI-2x, MACE-OFF23, GFN2-xTB, MMFF94 and UFF. It breaks the error down by strain level and by type of distortion, and tests whether disagreement inside a model ensemble warns of an unreliable answer.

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

On Windows, replace the first line with `conda env create -p .envs/core -f requirements/core-windows.yml`, activate that environment, and run `pip install -e . --no-deps`.

The second command creates a separate environment for each machine-learning potential, because their dependencies conflict. The full run takes a few hours on a laptop CPU and resumes if interrupted. For a quick check without those environments, run `python scripts/02_run_benchmark.py --limit 3 --methods gfn2-xtb mmff94 uff`.

## Methods and data

| Dataset | Geometries | Strain (kcal/mol) |
| :--- | :--- | :--- |
| [TorsionNet-500](https://doi.org/10.1021/acs.jcim.1c01346) | 500 drug-like fragments, 24 angles each | 0 to 22 |
| [Wiggle150](https://doi.org/10.1021/acs.jctc.5c00015) | 3 molecules, 1 relaxed and 50 distorted shapes each | 64 to 172, plus two below 1 |

Every reference energy is DLPNO-CCSD(T)/CBS. All energies are strain energies, relative to a named reference geometry of the same molecule, in kcal/mol. Sources, licences and possible overlap with training data are in [data/README.md](data/README.md).

Before any result is accepted, the pipeline must match the published Wiggle150 energies of AIMNet2, ANI-2x and GFN2-xTB to within 0.01 kcal/mol for every conformer.

## Limitations

- Wiggle150 covers three molecules, so its averages say little about other chemistry.
- There is no reference data between 22 and 64 kcal/mol. The two sides of that gap come from different molecules.
- Only neutral molecules made of H, C, N, O, F, S and Cl are covered.
- Distortion type is estimated from generic force constants, not from a quantum-mechanical decomposition.

## Citation and licence

To cite this study and its datasets, see [CITATION.cff](CITATION.cff). The code is under the [MIT licence](LICENSE). Data derived from Wiggle150 is under CC BY-NC 4.0. MACE-OFF23 weights are under an academic, non-commercial licence and are used here for comparison only.

# Data

Raw files are not committed. `python scripts/01_fetch_data.py` downloads them into `data/raw/` and checks every file against a pinned MD5.

All reference energies used in this study are **DLPNO-CCSD(T)/CBS**. No other level of theory enters any result.

| Dataset | Contents | Source | Licence |
| :--- | :--- | :--- | :--- |
| Wiggle150 structures and reference energies | 3 molecules, each with 1 relaxed and 50 strained geometries | [figshare 28775609](https://acs.figshare.com/articles/dataset/28775609) (supporting file 3) | CC BY-NC 4.0 |
| Wiggle150 published method energies | Energy and timing of every method in the paper, per conformer | [figshare 28775606](https://acs.figshare.com/articles/dataset/28775606) (supporting file 2) | CC BY-NC 4.0 |
| TorsionNet-500 geometries | 500 fragments, 24 geometries each, optimised at B3LYP/6-31G(d) with the torsion fixed | [pfizer-opensource/TorsionNet](https://github.com/pfizer-opensource/TorsionNet) | MIT |
| TorsionNet-500 coupled-cluster energies | DLPNO-CCSD(T)/CBS single points on those geometries, from [arXiv:2505.06462](https://arxiv.org/abs/2505.06462) | [ml-peg](https://github.com/ddmms/ml-peg) data bucket | Not stated by the host |

`results/benchmark.parquet` contains relative reference energies derived from these files. The Wiggle150 part is therefore subject to CC BY-NC 4.0, and the MIT licence of this repository covers the code only.

The TorsionNet-500 archive also carries a DFT energy for every geometry. It is not used.

## Coverage

Strain energies run from 0 to 22.3 kcal/mol in TorsionNet-500. In Wiggle150 they run from 64.0 to 172.2, apart from two geometries below 1 kcal/mol. Nothing lies between 22.3 and 64.0.

## Could the test geometries be in the training data?

| Method | Training data, as documented | Wiggle150 | TorsionNet-500 |
| :--- | :--- | :--- | :--- |
| AIMNet2 | "A diverse dataset of organic and main-group molecules" at wB97M-D3/def2-TZVPP ([model page](https://isayevlab.github.io/aimnetcentral/models/aimnet2/)) | No overlap documented | No overlap documented |
| MACE-OFF23 | A subset of SPICE version 1, larger QMugs molecules and water clusters at wB97M-D3(BJ)/def2-TZVPPD ([arXiv:2312.15211](https://arxiv.org/abs/2312.15211)) | No overlap documented | Used by its authors as an evaluation set |
| ANI-2x | Small organic molecules with H, C, N, O, S, F and Cl at wB97X/6-31G(d) ([Zenodo 10108942](https://zenodo.org/records/10108942)) | No overlap documented | No overlap documented |
| GFN2-xTB, MMFF94, UFF | Parametric methods | Not applicable | Not applicable |

This check is based on documentation, not on a search of the training sets. The Wiggle150 geometries were published in 2025, after these models were released, but the three parent molecules are common drugs or metabolites and other geometries of them may have been trained on.

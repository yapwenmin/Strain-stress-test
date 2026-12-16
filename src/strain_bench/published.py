"""Published numbers this pipeline must reproduce.

Wiggle150 supporting information lists an energy for every conformer and
method, so the comparison is made per conformer and not only on the averages.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

#: Wiggle150 Table S1, (MAE, RMSE) in kcal/mol against DLPNO-CCSD(T)/CBS.
WIGGLE150 = {
    "aimnet2": (2.39, 3.13),
    "ani2x": (4.41, 5.41),
    "gfn2-xtb": (14.6, 15.2),
}

#: arXiv:2505.06462 Table 1, RMSD in kcal/mol against DLPNO-CCSD(T)/CBS over
#: all scan points, zero at the reference-level minimum.
TORSIONNET500_RMSD = {"aimnet2": 0.62, "ani2x": 1.34}

#: The published AIMNet2 energies come from this ensemble member alone.
AIMNET2_PUBLISHED_MEMBER = 0

_SI_NAMES = {"aimnet2": "aimnet2", "ani2x": "ani2x", "gfn2-xtb": "xtb2"}


def wiggle150_energies(raw_dir: Path) -> pd.DataFrame:
    """Published relative energies, kcal/mol: one row per conformer, one column per method."""
    table = pd.read_excel(raw_dir / "wiggle150_energies.xlsx")
    table["method"] = table["method"].astype(str)
    wide = table.pivot(index="molName", columns="method", values="energy")
    reference = wide.index.str.split("_").str[0] + "_00"
    relative = wide - wide.loc[reference].to_numpy()
    return relative[list(_SI_NAMES.values())].rename(columns={v: k for k, v in _SI_NAMES.items()})


def comparable_energy(frame: pd.DataFrame, method: str) -> pd.Series:
    """Our energies in the form that was published, indexed by conformer.

    AIMNet2 was published for one ensemble member; the headline results here
    use the mean of all four.
    """
    part = frame[frame["method"] == method].set_index("conformer")
    if method == "aimnet2":
        return part["member_energies"].map(lambda m: float(m[AIMNET2_PUBLISHED_MEMBER]))
    return part["energy"]

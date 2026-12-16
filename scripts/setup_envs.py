"""Create one virtual environment per ML potential under .envs/.

AIMNet2, ANI-2x and MACE pin conflicting dependencies, so each gets its own
environment with exact versions from ``requirements/``.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENVIRONMENTS = ("aimnet", "ani", "mace")


def create(name: str) -> None:
    """Create one environment and install its pinned requirements."""
    target = ROOT / ".envs" / name
    python = target / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
    if not python.exists():
        venv.create(target, with_pip=True)
    requirements = ROOT / "requirements" / f"{name}.txt"
    subprocess.run([str(python), "-m", "pip", "install", "-r", str(requirements)], check=True)


def main() -> None:
    """Set up the requested environments."""
    if not (3, 11) <= sys.version_info[:2] <= (3, 12):
        raise SystemExit("AIMNet2 needs Python 3.11 or 3.12")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("names", nargs="*", default=ENVIRONMENTS, choices=ENVIRONMENTS)
    for name in parser.parse_args().names:
        create(name)


if __name__ == "__main__":
    main()

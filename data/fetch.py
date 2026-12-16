"""Download the raw datasets and verify their checksums.

Nothing here is committed: the files belong to their publishers. See
``data/README.md`` for sources and licences.
"""

from __future__ import annotations

import hashlib
import sys
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path

RAW_DIR = Path(__file__).resolve().parent / "raw"


@dataclass(frozen=True)
class Source:
    """One remote file, pinned by MD5 so upstream changes fail loudly."""

    filename: str
    url: str
    md5: str


SOURCES: tuple[Source, ...] = (
    Source(
        "wiggle150_energies.xlsx",
        "https://ndownloader.figshare.com/files/53596424",
        "1dd50eeb83198dcc245f9bf8e4383197",
    ),
    Source(
        "wiggle150_structures.xyz",
        "https://ndownloader.figshare.com/files/53596427",
        "eb3c137c40e51661a11406845005fa3a",
    ),
    Source(
        "torsionnet500_ccsdt.zip",
        "https://s3.echo.stfc.ac.uk/ml-peg-data/inputs/conformers/TorsionNet500/TorsionNet500.zip",
        "a014b5f3f4912384480fc7fc089cfebd",
    ),
    Source(
        "torsionnet500_qm_opt_geometries.sdf",
        "https://media.githubusercontent.com/media/pfizer-opensource/TorsionNet/"
        "0bce68044fbbd2de5d06d4143bae9ee6b4eb3ad8/data/TorsionNet500_qm_opt_geometries.sdf",
        "1749fed3c3ffd0c64548099a5c162c7e",
    ),
)


def md5sum(path: Path) -> str:
    """MD5 of a file as lowercase hex."""
    digest = hashlib.md5(usedforsecurity=False)
    with path.open("rb") as handle:
        while chunk := handle.read(1 << 20):
            digest.update(chunk)
    return digest.hexdigest()


def fetch(source: Source, directory: Path) -> Path:
    """Download one file unless a verified copy is already present."""
    target = directory / source.filename
    if target.exists() and md5sum(target) == source.md5:
        print(f"ok       {source.filename}")
        return target
    print(f"download {source.filename}")
    request = urllib.request.Request(source.url, headers={"User-Agent": "strain-bench"})
    partial = target.with_suffix(target.suffix + ".part")
    with urllib.request.urlopen(request, timeout=120) as response, partial.open("wb") as out:
        while chunk := response.read(1 << 20):
            out.write(chunk)
    found = md5sum(partial)
    if found != source.md5:
        partial.unlink()
        raise RuntimeError(f"{source.filename}: expected MD5 {source.md5}, got {found}")
    partial.replace(target)
    return target


def main(directory: Path = RAW_DIR) -> None:
    """Fetch every source and unpack the archive."""
    directory.mkdir(parents=True, exist_ok=True)
    for source in SOURCES:
        path = fetch(source, directory)
        if path.suffix == ".zip":
            with zipfile.ZipFile(path) as archive:
                archive.extractall(directory)


if __name__ == "__main__":
    sys.exit(main())

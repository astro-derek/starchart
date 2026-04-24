from __future__ import annotations

from pathlib import Path

from starchart.catalog import DATA_DIR


def load_boundaries(data_dir: Path = DATA_DIR):
    boundaries = []
    with (data_dir / "boundaries.dat").open(encoding="utf-8") as data:
        for line in data:
            cols = line.lstrip().split()
            boundaries.append(
                {
                    "ra": float(cols[0]),
                    "dec": float(cols[1]),
                    "con": cols[2],
                    "flag": cols[3],
                }
            )
    return boundaries


def load_figures(data_dir: Path = DATA_DIR):
    lines = []
    with (data_dir / "conlines.csv").open(encoding="utf-8") as data:
        for line in data:
            cols = line.lstrip().split(",")
            lines.append(
                {
                    "con": cols[0],
                    "startRa": float(cols[1]) / 1000,
                    "startDec": float(cols[2]) / 100,
                    "endRa": float(cols[3]) / 1000,
                    "endDec": float(cols[4]) / 100,
                }
            )
    return lines


def load_names(data_dir: Path = DATA_DIR):
    names = []
    with (data_dir / "names.csv").open(encoding="utf-8") as data:
        for line in data:
            cols = line.split(",")
            names.append(
                {
                    "name": cols[0],
                    "abbr": cols[1],
                    "ra": float(cols[2]),
                    "dec": float(cols[3]),
                }
            )
    return names


def load_doubles_index(data_dir: Path = DATA_DIR) -> frozenset:
    """Return a frozenset of integer HIP IDs that appear in the doubles catalog.

    Reads doubles2.txt (Washington Double Star / HIP cross-match). Each line
    has the form:
        <flags>  <HIP>  <coord-designator>  <WDS-designation>
    where <HIP> is the second whitespace-delimited token.
    """
    doubles_path = data_dir / "doubles2.txt"
    if not doubles_path.exists():
        return frozenset()
    hip_ids: set[int] = set()
    with doubles_path.open(encoding="utf-8", errors="replace") as f:
        for line in f:
            parts = line.split()
            if len(parts) >= 2:
                try:
                    hip_ids.add(int(parts[1]))
                except ValueError:
                    pass
    return frozenset(hip_ids)


def load_variables_index(data_dir: Path = DATA_DIR) -> frozenset:
    """Return a frozenset of integer HIP IDs flagged as variable.

    Reads doubles2.txt and selects rows where the leading flag column
    contains 'V' (variability-induced movers from the Hipparcos Double
    & Multiple Annex). The flag column occupies the first ~5 characters
    before the HIP token.
    """
    doubles_path = data_dir / "doubles2.txt"
    if not doubles_path.exists():
        return frozenset()
    hip_ids: set[int] = set()
    with doubles_path.open(encoding="utf-8", errors="replace") as f:
        for line in f:
            parts = line.split()
            if len(parts) < 2:
                continue
            # Flag column is everything before the HIP token; check for 'V'.
            hip_index = line.find(parts[1])
            flag_field = line[:hip_index]
            if "V" in flag_field:
                try:
                    hip_ids.add(int(parts[1]))
                except ValueError:
                    pass
    return frozenset(hip_ids)

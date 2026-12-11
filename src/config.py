"""
Project-wide paths and constants for the SI 671 chess behaviour project.

Every notebook does `import config as C` and uses these paths, so all data,
tables and figures land in the same predictable places:

SI671/
├── data/
│   ├── raw/        the three Lichess PGN files
│   ├── parsed/     one Parquet table per format (01_parse_pgn)
│   └── features/   derived tables (pace events, board features, timelines)
├── notebooks/      00_setup ... 12_report_pack
├── results/        one folder per notebook, each with tables/ and figures/
└── src/            helper modules (this file, parsers, feature extractors)
"""
from pathlib import Path
import os

import numpy as np

# Project root = the folder that contains src/ (works on any machine)
ROOT = Path(os.environ.get("SI671_ROOT", Path(__file__).resolve().parents[1]))

DATA = ROOT / "data"
RAW = DATA / "raw"
PARSED = DATA / "parsed"
FEATURES = DATA / "features"
RESULTS = ROOT / "results"
NOTEBOOKS = ROOT / "notebooks"

MODES = ["classical", "rapid", "blitz"]                 # parse / processing order (smallest first)
FORMATS = ["Blitz", "Rapid", "Classical"]               # display order (fastest first)
MODE_TO_FORMAT = {"classical": "Classical", "rapid": "Rapid", "blitz": "Blitz"}
RAW_FILES = {m: RAW / f"lichess_{m}_upto_june15_2018.pgn" for m in MODES}

# Rating groups used throughout the project (left-closed: 1200 belongs to 1200-1599)
RATING_BINS = [-np.inf, 1200, 1600, 2000, np.inf]
RATING_LABELS = ["<1200", "1200-1599", "1600-1999", "2000+"]

# Shared definitions
PROVISIONAL_DIFF = 40        # |rating change| > 40 in one game -> provisional rating
SESSION_GAP_MIN = 30         # a gap of more than 30 min between games starts a new session
REMATCH_GAP_MIN = 5          # next game vs the same opponent within 5 min of the end -> immediate rematch

FORMAT_COLORS = {"Blitz": "#4C72B0", "Rapid": "#DD8452", "Classical": "#55A868"}


def ensure_structure():
    """Create the full folder structure (safe to call repeatedly)."""
    for d in [RAW, PARSED, FEATURES, RESULTS, NOTEBOOKS]:
        d.mkdir(parents=True, exist_ok=True)
    return ROOT


class ResultDirs:
    """results/<name>/tables and results/<name>/figures for one notebook."""

    def __init__(self, name):
        self.root = RESULTS / name
        self.tables = self.root / "tables"
        self.figures = self.root / "figures"
        for d in (self.root, self.tables, self.figures):
            d.mkdir(parents=True, exist_ok=True)

    def save_table(self, df, name, index=True):
        path = self.tables / f"{name}.csv"
        df.to_csv(path, index=index)
        print(f"saved table  -> {path.relative_to(ROOT)}")

    def save_fig(self, fig, name):
        path = self.figures / f"{name}.png"
        fig.savefig(path, dpi=150, bbox_inches="tight")
        print(f"saved figure -> {path.relative_to(ROOT)}")

    def save_text(self, text, name):
        path = self.root / name
        path.write_text(text, encoding="utf-8")
        print(f"saved file   -> {path.relative_to(ROOT)}")

    def __repr__(self):
        return f"ResultDirs({self.root})"


def results_dir(name):
    return ResultDirs(name)


def rating_group(elo):
    import pandas as pd
    return pd.cut(elo, RATING_BINS, labels=RATING_LABELS, right=False)


def elo_expected(own, opp):
    """Elo expected score for `own` against `opp`."""
    return 1.0 / (1.0 + 10.0 ** ((np.asarray(opp, dtype=float) - np.asarray(own, dtype=float)) / 400.0))


def part_files(mode, root=None):
    """Sorted list of Parquet part files for one format under data/parsed (or another root)."""
    base = Path(root) if root else PARSED
    return sorted((base / mode).glob("part-*.parquet"))


def plot_style():
    import matplotlib.pyplot as plt
    plt.rcParams.update({
        "figure.dpi": 110, "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.alpha": 0.25, "axes.titleweight": "bold",
        "axes.titlesize": 11, "font.size": 10,
    })

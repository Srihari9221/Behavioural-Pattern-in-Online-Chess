"""
Time-use profiles: how players spend their clock over the course of a game.

Used by notebooks/10_outcomes_and_prediction.ipynb. Each worker processes one 20,000-game block
(optionally a random sample of it) and returns small aggregated sums, so the full
data never has to be loaded at once.

For every timed move of every player (first, untimed move excluded) we record, by
format x rating group x move number (1..MAX_MOVE):
  rel_time   = seconds spent / expected seconds per move, where
               expected = (base + 40 x increment) / 40  (Lichess's 40-move estimate)
               1.0 = the move took the "average" share of the time budget
  clock_frac = clock left after the move / base time
"""
import numpy as np
import pandas as pd

import config as C
import parallel

MAX_MOVE = 80
COLUMNS = ["white_elo", "black_elo", "base_s", "inc_s", "move_times_s", "clocks_s"]
_RG_EDGES = [1200, 1600, 2000]


def _rg_index(elo):
    return int(np.searchsorted(_RG_EDGES, elo, side="right"))


def process_block(mode, path, rg, sample=None):
    """Worker: returns ({(rating_group_idx): arrays}, n_games)."""
    df = parallel.read_block(path, rg, columns=COLUMNS, sample=sample)
    shape = (len(C.RATING_LABELS), MAX_MOVE + 1)
    s_rel = np.zeros(shape)
    s_rel2 = np.zeros(shape)
    s_clk = np.zeros(shape)
    cnt = np.zeros(shape)
    for g in df.itertuples(index=False):
        mt, clk = g.move_times_s, g.clocks_s
        if mt is None or clk is None or not g.base_s:
            continue
        mt = np.asarray(mt, dtype=float)
        clk = np.asarray(clk, dtype=float)
        exp_per_move = (g.base_s + 40 * g.inc_s) / 40.0
        for side, elo in ((0, g.white_elo), (1, g.black_elo)):
            if elo is None or np.isnan(elo):
                continue
            t = mt[side::2][1:]          # skip the untimed first move
            c = clk[side::2][1:]
            n = min(len(t), MAX_MOVE - 1)
            if n <= 0:
                continue
            moves = np.arange(2, n + 2)  # move numbers 2..n+1
            r = _rg_index(elo)
            rel = t[:n] / exp_per_move
            np.add.at(s_rel[r], moves, rel)
            np.add.at(s_rel2[r], moves, rel ** 2)
            np.add.at(s_clk[r], moves, c[:n] / g.base_s)
            np.add.at(cnt[r], moves, 1)
    return {"rel": s_rel, "rel2": s_rel2, "clk": s_clk, "n": cnt}, len(df)


def run(sample_per_block=2000, workers=None):
    """Aggregate over all blocks. Returns a long DataFrame:
    format, rating_group, move_no, n, rel_time_mean, rel_time_se, clock_frac_mean."""
    tasks = parallel.blocks()
    totals = {}

    def collect(task, res, n):
        m = task[0]
        if m not in totals:
            totals[m] = {k: v.copy() for k, v in res.items()}
        else:
            for k in res:
                totals[m][k] += res[k]

    parallel.run(process_block, tasks, "time profiles", workers=workers, on_result=collect, sample=sample_per_block)
    rows = []
    for m, t in totals.items():
        for r, lab in enumerate(C.RATING_LABELS):
            for mv in range(2, MAX_MOVE + 1):
                n = t["n"][r, mv]
                if n < 50:
                    continue
                mean = t["rel"][r, mv] / n
                var = max(t["rel2"][r, mv] / n - mean ** 2, 0)
                rows.append({"format": C.MODE_TO_FORMAT[m], "rating_group": lab, "move_no": mv, "n": int(n),
                             "rel_time_mean": mean, "rel_time_se": np.sqrt(var / n),
                             "clock_frac_mean": t["clk"][r, mv] / n})
    return pd.DataFrame(rows)

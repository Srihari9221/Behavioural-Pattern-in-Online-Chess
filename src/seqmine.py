"""
Contiguous sequential pattern mining over per-player game sequences.

Each player's games form a sequence of tokens (one token per game). For every
pattern P of length k (the k games just before a game) we count how often the
NEXT game has the property of interest (here: an unfamiliar opening), giving
rules  P -> next game property  with support, confidence and lift.

This is sequential pattern mining restricted to consecutive games, which is the
right notion here: a streak is by definition a run of consecutive games.
Vectorised with numpy, so it runs on millions of games in seconds.
"""
import numpy as np
import pandas as pd


def prefix_windows(codes, new_group, k):
    """For each row i, the codes of rows i-k .. i-1 (oldest first) and whether all of
    them belong to the same group (player) as row i."""
    n = len(codes)
    idx = np.arange(n)
    group_start = np.maximum.accumulate(np.where(new_group, idx, 0))
    valid = idx - k >= group_start
    prev = np.full((n, k), -1, dtype=np.int64)
    for j in range(1, k + 1):
        prev[j:, k - j] = codes[:-j]
    return prev, valid


def rules_next(codes, new_group, target, eligible, labels, k_max=4, min_count=100):
    """Rules  (previous k tokens) -> target  for k = 1..k_max.

    codes     int array, token per game (indices into labels)
    new_group bool array, True at the first game of each player
    target    bool array, property of the game being predicted
    eligible  bool array, which games can be predicted (e.g. enough history)
    """
    out = []
    base = target[eligible].mean()
    n_tok = len(labels)
    for k in range(1, k_max + 1):
        prev, valid = prefix_windows(codes, new_group, k)
        m = valid & eligible
        key = np.zeros(m.sum(), dtype=np.int64)
        for j in range(k):
            key = key * n_tok + prev[m, j]
        df = pd.DataFrame({"key": key, "y": target[m]})
        g = df.groupby("key").y.agg(["size", "sum"])
        g = g[g["size"] >= min_count]
        total = m.sum()
        for kk, row in g.iterrows():
            toks = []
            x = kk
            for _ in range(k):
                toks.append(labels[x % n_tok])
                x //= n_tok
            pattern = " → ".join(reversed(toks))
            conf = row["sum"] / row["size"]
            out.append({"pattern": pattern, "k": k, "n": int(row["size"]),
                        "support": row["sum"] / total, "pattern_share": row["size"] / total,
                        "confidence": conf, "lift": conf / base})
    r = pd.DataFrame(out)
    return r.sort_values("lift", ascending=False).reset_index(drop=True) if len(r) else r

"""
Apriori frequent-itemset mining and association rules, written for large boolean tables.

Each item (a True/False column) is stored as a packed bitset (8 rows per byte),
so the support of an itemset is a bitwise AND of its items' bitsets plus a
popcount. That keeps millions of rows fast and memory-light, and lets us show
a progress bar per level.

Standard Apriori (Agrawal & Srikant, 1994):
  level 1: count every single item, keep those with support >= min_support
  level k: join frequent (k-1)-itemsets that share their first k-2 items,
           prune candidates with an infrequent (k-1)-subset, count the rest
"""
from itertools import combinations

import numpy as np
import pandas as pd

try:
    from tqdm.auto import tqdm
except ImportError:  # pragma: no cover
    tqdm = None

_POP = np.array([bin(i).count("1") for i in range(256)], dtype=np.uint8)


def _count(bits):
    return int(_POP[bits].sum(dtype=np.int64))


def apriori(df, min_support=0.01, max_len=4, progress=True):
    """Frequent itemsets of a boolean DataFrame.

    Returns DataFrame [itemset (tuple of column names), length, support, count].
    """
    names = list(df.columns)
    n = len(df)
    min_count = int(np.ceil(min_support * n))
    packed = {i: np.packbits(df[c].to_numpy(dtype=bool)) for i, c in enumerate(names)}

    freq = {}
    level = []
    for i in range(len(names)):
        c = _count(packed[i])
        if c >= min_count:
            freq[(i,)] = c
            level.append((i,))
    cache = {(i,): packed[i] for (i,) in level}

    k = 2
    while level and k <= max_len:
        level_set = set(level)
        cands = []
        for a_idx in range(len(level)):
            a = level[a_idx]
            for b_idx in range(a_idx + 1, len(level)):
                b = level[b_idx]
                if a[:-1] != b[:-1]:
                    continue
                c = a + (b[-1],)
                if all(s in level_set for s in combinations(c, k - 1)):
                    cands.append(c)
        it = tqdm(cands, desc=f"Apriori level {k}", unit="itemset", leave=False) if (progress and tqdm and cands) else cands
        new_level, new_cache = [], {}
        for c in it:
            bits = cache[c[:-1]] & packed[c[-1]]
            cnt = _count(bits)
            if cnt >= min_count:
                freq[c] = cnt
                new_level.append(c)
                if k < max_len:
                    new_cache[c] = bits
        level = sorted(new_level)
        cache = new_cache
        k += 1

    out = pd.DataFrame([(tuple(names[i] for i in s), len(s), cnt / n, cnt) for s, cnt in freq.items()],
                       columns=["itemset", "length", "support", "count"])
    return out.sort_values(["length", "support"], ascending=[True, False]).reset_index(drop=True)


def rules_to_target(itemsets, target, min_confidence=0.0, min_lift=0.0):
    """Association rules X -> {target}, from frequent itemsets that include the target.

    support    = P(X and target)
    confidence = P(target | X)
    lift       = confidence / P(target)
    leverage   = P(X and target) - P(X) P(target)
    """
    sup = {frozenset(s): v for s, v in zip(itemsets.itemset, itemsets.support)}
    cnt = {frozenset(s): v for s, v in zip(itemsets.itemset, itemsets["count"])}
    p_t = sup.get(frozenset([target]))
    if p_t is None:
        raise ValueError(f"target {target} is not frequent at this min_support")
    rows = []
    for s in itemsets.itemset:
        fs = frozenset(s)
        if target not in fs or len(fs) < 2:
            continue
        x = fs - {target}
        if x not in sup:
            continue
        conf = sup[fs] / sup[x]
        lift = conf / p_t
        if conf >= min_confidence and lift >= min_lift:
            rows.append({"antecedent": " & ".join(sorted(x)), "n_items": len(x),
                         "support": sup[fs], "antecedent_support": sup[x], "count": cnt[fs],
                         "confidence": conf, "lift": lift, "leverage": sup[fs] - sup[x] * p_t})
    r = pd.DataFrame(rows)
    if len(r):
        r = r.sort_values("lift", ascending=False).reset_index(drop=True)
    return r


def prune_redundant(rules, tol=0.01):
    """Drop a rule if a simpler rule (subset antecedent) already has a lift within `tol` of it
    or higher: the extra items add nothing."""
    if rules.empty:
        return rules
    keep = []
    sets = [frozenset(a.split(" & ")) for a in rules.antecedent]
    lifts = rules.lift.to_numpy()
    for i, (s, l) in enumerate(zip(sets, lifts)):
        redundant = any(sets[j] < s and lifts[j] >= l - tol for j in range(len(sets)))
        keep.append(not redundant)
    return rules[keep].reset_index(drop=True)

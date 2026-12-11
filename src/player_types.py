"""
Player features and style clustering for any subset of the timeline.

Used by notebooks/11_robustness.ipynb to build player profiles from one period
(e.g. the first week) and test them against behaviour in another period.
The feature definitions are the same as in 08_player_clustering.
"""
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.preprocessing import StandardScaler

import config as C

COLUMNS = ["player", "game_id", "color", "format", "result", "score", "elo", "score_minus_expected", "end_type",
           "n_plies", "base_s", "inc_s", "own_median_move_s", "own_low_time_share", "own_max_adv",
           "own_queen_lost_net", "opening_family", "prior_games_color", "prior_same_opening_color",
           "immediate_rematch", "session_id", "game_in_session", "last_in_session", "prev_result"]

# same style features as section 6b of 08 (format, activity and rating excluded)
STYLE_FEATS = ["score_vs_expected", "draw_rate", "pace_index", "time_trouble_share", "timeout_loss_rate",
               "timeout_win_rate", "mate_win_share", "resign_loss_share", "avg_moves", "lost_winning_rate",
               "queen_blunder_rate", "opening_entropy", "new_opening_rate", "rematch_after_loss",
               "stop_after_loss", "games_per_session", "tilt", "pace_reaction"]


def player_features(tl, pace_events=None, min_pace_events=3, min_tilt_games=5):
    """One row per player. `tl` = timeline rows (any subset, sorted by player and time).
    `pace_events` = DataFrame with game_id, reactor_color, did (from 03), or None."""
    tl = tl.copy()
    tl["player"] = tl["player"].cat.remove_unused_categories()
    g = tl.groupby("player", observed=True)
    f = pd.DataFrame({"games": g.size()})
    for fm in C.FORMATS:
        f[f"share_{fm.lower()}"] = (tl["format"] == fm).groupby(tl.player, observed=True).mean()
    f["games_per_session"] = f.games / g.session_id.nunique()
    f["mean_elo"] = g.elo.mean()
    f["score_vs_expected"] = g.score_minus_expected.mean()
    f["draw_rate"] = (tl.result == "D").groupby(tl.player, observed=True).mean()

    per_move = (tl.base_s + 40 * tl.inc_s) / 40
    f["pace_index"] = (tl.own_median_move_s / per_move).groupby(tl.player, observed=True).median()
    f["time_trouble_share"] = g.own_low_time_share.mean()
    by_p = lambda s: s.groupby(tl.player, observed=True).mean()
    f["timeout_loss_rate"] = by_p((tl.end_type == "timeout") & (tl.result == "L"))
    f["timeout_win_rate"] = by_p((tl.end_type == "timeout") & (tl.result == "W"))

    W_ = tl[tl.result == "W"]
    L_ = tl[tl.result == "L"]
    f["mate_win_share"] = (W_.end_type == "checkmate").groupby(W_.player, observed=True).mean()
    f["resign_loss_share"] = (L_.end_type == "resignation").groupby(L_.player, observed=True).mean()
    f["avg_moves"] = g.n_plies.mean() / 2
    f["lost_winning_rate"] = (L_.own_max_adv >= 3).groupby(L_.player, observed=True).mean()
    f["queen_blunder_rate"] = by_p(tl.own_queen_lost_net <= -5)

    oc = tl.groupby(["player", "opening_family"], observed=True).size().rename("n").reset_index()
    oc = oc[oc.n > 0]
    oc["p"] = oc.n / oc.groupby("player", observed=True).n.transform("sum")
    f["opening_entropy"] = (-(oc.p * np.log2(oc.p))).groupby(oc.player, observed=True).sum()
    el = tl[tl.prior_games_color >= 10]
    f["new_opening_rate"] = (el.prior_same_opening_color == 0).groupby(el.player, observed=True).mean()
    f["rematch_after_loss"] = L_.immediate_rematch.astype(float).groupby(L_.player, observed=True).mean()
    f["stop_after_loss"] = L_.last_in_session.astype(float).groupby(L_.player, observed=True).mean()

    f["pace_reaction"] = np.nan
    f["pace_reaction_events"] = 0
    if pace_events is not None and len(pace_events):
        who = tl[["game_id", "color", "player"]].rename(columns={"color": "reactor_color"})
        who = who.assign(game_id=who.game_id.astype(str), reactor_color=who.reactor_color.astype(str))
        ev = pace_events.assign(game_id=pace_events.game_id.astype(str),
                                reactor_color=pace_events.reactor_color.astype(str)).merge(who, on=["game_id", "reactor_color"])
        pr = ev.groupby("player", observed=True).did.agg(["mean", "size"])
        f["pace_reaction"] = pr["mean"].where(pr["size"] >= min_pace_events)
        f["pace_reaction_events"] = pr["size"].reindex(f.index).fillna(0)

    ts = tl[tl.game_in_session > 1]
    after = (ts.groupby(["player", ts.prev_result.astype(str)], observed=True)
               .score_minus_expected.agg(["mean", "size"]).unstack())
    if {"L", "W"} <= set(after["mean"].columns):
        ok = (after["size"]["L"] >= min_tilt_games) & (after["size"]["W"] >= min_tilt_games)
        f["tilt"] = (after["mean"]["L"] - after["mean"]["W"]).where(ok)
    else:
        f["tilt"] = np.nan
    return f


def standardise(F, feats):
    X = F[feats].astype(float).copy()
    X = X.fillna(X.median())
    X = X.clip(X.quantile(0.01), X.quantile(0.99), axis=1)
    return pd.DataFrame(StandardScaler().fit_transform(X), index=X.index, columns=feats)


def style_cluster(F, feats=STYLE_FEATS, k_range=range(3, 7), seed=0, sil_sample=20_000):
    """K-means on standardised `feats`, k chosen by silhouette. Labels are ordered by size (0 = largest).
    Returns dict with labels, k, selection table, z-profiles, stability ARI."""
    Z = standardise(F, feats)
    sidx = Z.sample(n=min(sil_sample, len(Z)), random_state=seed).index
    rows, models = [], {}
    for k in k_range:
        km = KMeans(n_clusters=k, n_init=10, random_state=seed).fit(Z)
        models[k] = km
        lab = pd.Series(km.labels_, index=Z.index)
        rows.append({"k": k, "silhouette": silhouette_score(Z.loc[sidx], lab.loc[sidx]),
                     "smallest_cluster_%": 100 * lab.value_counts(normalize=True).min()})
    sel = pd.DataFrame(rows).set_index("k")
    k = int(sel.silhouette.idxmax())
    lab = pd.Series(models[k].labels_, index=Z.index)
    lab = lab.map({c: i for i, c in enumerate(lab.value_counts().index)})
    half = np.random.default_rng(seed).random(len(Z)) < 0.5
    a = KMeans(n_clusters=k, n_init=10, random_state=1).fit(Z[half]).predict(Z)
    b = KMeans(n_clusters=k, n_init=10, random_state=2).fit(Z[~half]).predict(Z)
    prof = Z.groupby(lab).mean()
    distinct = pd.Series({c: ", ".join(f"{'high' if prof.loc[c, x] > 0 else 'low'} {x} ({prof.loc[c, x]:+.1f})"
                                       for x in prof.loc[c].abs().sort_values(ascending=False).index[:4])
                          for c in prof.index}, name="most distinctive features (z-score)")
    return {"labels": lab, "k": k, "selection": sel, "profiles_z": prof, "distinct": distinct,
            "ari": adjusted_rand_score(a, b), "silhouette": sel.silhouette.max()}

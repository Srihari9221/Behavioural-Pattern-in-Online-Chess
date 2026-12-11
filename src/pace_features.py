"""
Pace analysis feature extraction.

Question: after the opponent makes several unusually fast moves in a row,
does a player change how long they think?

For every game this finds "fast runs" by one side, then measures the other
side's (the reactor's) move times just before and just after the run. Each
event gets a matched control from the same game and same reactor: a stretch
of the same length where the opponent was NOT playing fast. The difference
between the event change and the control change is the effect estimate.

Runs in parallel over 20,000-game blocks of data/parsed (see parallel.py).
Used by notebooks/03_pace_analysis.ipynb.
"""
import random
import zlib
from dataclasses import dataclass, asdict

import numpy as np
import pandas as pd

import config as C
import parallel


@dataclass(frozen=True)
class Params:
    fast_ratio: float = 0.5      # a move is "fast" if time < fast_ratio * mover's median time
    run_len: int = 3             # minimum consecutive fast opponent moves
    window: int = 3              # reactor moves before / after the run
    min_plies: int = 20          # skip very short games
    min_timed_moves: int = 10    # per side, to estimate a median
    min_median_s: float = 2.0    # clocks are whole seconds; need median >= 2s to call a move "fast"
    pressure_frac: float = 0.10  # drop windows where reactor's clock < 10% of base time
    opening_end: int = 10        # phases by move number: opening <= 10
    middlegame_end: int = 30     #                        middlegame 11-30, endgame > 30


RATING_BINS = C.RATING_BINS
RATING_LABELS = C.RATING_LABELS
COLUMNS = ["game_id", "moves_san", "time_control", "base_s", "inc_s",
           "white", "black", "white_elo", "black_elo",
           "white_rating_diff", "black_rating_diff", "result",
           "termination", "n_plies", "clocks_s", "move_times_s"]


def phase_of(move_no, p):
    if move_no <= p.opening_end:
        return "opening"
    if move_no <= p.middlegame_end:
        return "middlegame"
    return "endgame"


def _runs(flags, min_len):
    """Maximal runs of True in a list -> list of (start_idx, end_idx) inclusive."""
    out, start = [], None
    for i, f in enumerate(flags):
        if f and start is None:
            start = i
        elif not f and start is not None:
            if i - start >= min_len:
                out.append((start, i - 1))
            start = None
    if start is not None and len(flags) - start >= min_len:
        out.append((start, len(flags) - 1))
    return out


def _window_stats(p_first, p_last, r_plies, mt, clk, med_r, floor_clock, K):
    """Reactor's K moves before p_first and K moves after p_last.
    Returns (before_rel_list, after_rel_list, before_s, after_s, window_plies) or None."""
    before = [q for q in r_plies if q < p_first][-K:]
    after = [q for q in r_plies if q > p_last][:K]
    if len(before) < K or len(after) < K:
        return None
    # time pressure: reactor's clock must stay above the floor in both windows
    if min(clk[q] for q in before + after) < floor_clock:
        return None
    b = [mt[q] / med_r for q in before]
    a = [mt[q] / med_r for q in after]
    return b, a, sum(mt[q] for q in before) / K, sum(mt[q] for q in after) / K, before + after


def game_events(g, p):
    """All fast-run events (with matched controls) in one game. g is a dict-like row."""
    n = g["n_plies"]
    mt, clk = g["move_times_s"], g["clocks_s"]
    base = g["base_s"]
    if mt is None or clk is None or n < p.min_plies or not base:
        return []
    mt, clk = list(mt), list(clk)
    floor_clock = p.pressure_frac * base
    # "forcing" half-moves: captures, checks, mates, promotions. A sequence without any is "quiet".
    moves = g.get("moves_san")
    forcing = [("x" in m) or ("+" in m) or ("#" in m) or ("=" in m) for m in moves] if moves is not None else None

    # timed plies per side (each side's first move isn't timed on Lichess)
    plies = {s: list(range(s + 2, n, 2)) for s in (0, 1)}
    if min(len(plies[0]), len(plies[1])) < p.min_timed_moves:
        return []
    med = {s: float(np.median([mt[q] for q in plies[s]])) for s in (0, 1)}

    res = g["result"]
    score_white = 1.0 if res == "1-0" else 0.0 if res == "0-1" else 0.5
    rng = random.Random(zlib.crc32(str(g["game_id"]).encode()))
    events = []

    for opp in (0, 1):
        r = 1 - opp
        if med[opp] < p.min_median_s or med[r] < p.min_median_s:
            continue
        o_plies, r_plies = plies[opp], plies[r]
        fast = [mt[q] < p.fast_ratio * med[opp] for q in o_plies]
        runs = _runs(fast, p.run_len)
        if not runs:
            continue

        # control candidates: run_len consecutive opponent moves with no fast move
        L = p.run_len
        ctrl_cands = []
        for i in range(0, len(o_plies) - L + 1):
            if any(fast[i:i + L]):
                continue
            w = _window_stats(o_plies[i], o_plies[i + L - 1], r_plies, mt, clk, med[r], floor_clock, p.window)
            if w is not None:
                ctrl_cands.append((phase_of(o_plies[i + L - 1] // 2 + 1, p), i, w))  # (phase, start idx, windows)

        r_elo = g["white_elo"] if r == 0 else g["black_elo"]
        o_elo = g["black_elo"] if r == 0 else g["white_elo"]
        r_diff = g["white_rating_diff"] if r == 0 else g["black_rating_diff"]
        r_score = score_white if r == 0 else 1.0 - score_white

        for s_i, e_full in runs:
            # Event is anchored at the run_len-th fast move: "the opponent has just made
            # run_len fast moves in a row". The full run length is kept as a covariate.
            e_i = s_i + L - 1
            p_first, p_last = o_plies[s_i], o_plies[e_i]
            w = _window_stats(p_first, p_last, r_plies, mt, clk, med[r], floor_clock, p.window)
            if w is None:
                continue
            b, a, b_s, a_s, w_plies = w
            move_no = p_last // 2 + 1
            ph = phase_of(move_no, p)

            # matched control: same game, same reactor, opponent made no fast move, not
            # overlapping the run. Among those, pick the one whose BEFORE window is closest
            # to the event's before window (so both start from the same pace; otherwise
            # regression to the mean alone would create an effect). Ties -> nearest in move number.
            cands = [c for c in ctrl_cands
                     if c[1] + L - 1 < s_i - p.window or c[1] > e_full + p.window]
            ctrl, ctrl_dist = None, None
            if cands:
                b_mean = float(np.mean(b))
                key = [(round(abs(float(np.mean(c[2][0])) - b_mean), 6),
                        abs(o_plies[c[1] + L - 1] - p_last) // 2) for c in cands]
                best = min(key)
                ctrl = rng.choice([c for c, k in zip(cands, key) if k == best])
                ctrl_dist = best[1]

            ev = {
                "game_id": g["game_id"], "format": g["format"], "time_control": g["time_control"],
                "base_s": base, "inc_s": g["inc_s"],
                "reactor_color": "white" if r == 0 else "black",
                "reactor_elo": r_elo, "opp_elo": o_elo, "reactor_rating_diff": r_diff,
                "reactor_score": r_score, "termination": g["termination"],
                "run_len": e_full - s_i + 1, "run_start_move": p_first // 2 + 1, "run_end_move": move_no, "phase": ph,
                "reactor_median_s": med[r], "opp_median_s": med[opp],
                "opp_run_mean_s": float(np.mean([mt[q] for q in o_plies[s_i:e_i + 1]])),  # first run_len moves
                "opp_clock_frac_at_run": clk[p_last] / base,
                "reactor_clock_frac_before": clk[[q for q in r_plies if q < p_first][-1]] / base,
                "before_s": b_s, "after_s": a_s,
                "before_rel": float(np.mean(b)), "after_rel": float(np.mean(a)),
            }
            for k in range(p.window):  # per-offset relative times for the event-study plot
                ev[f"b{p.window - k}"] = b[k]   # b3 = 3 moves before ... b1 = just before
                ev[f"a{k + 1}"] = a[k]          # a1 = first move after ...
            ev["delta_rel"] = ev["after_rel"] - ev["before_rel"]
            if forcing is not None:
                ev["run_quiet"] = not any(forcing[q] for q in o_plies[s_i:e_i + 1])
                ev["window_quiet"] = not any(forcing[q] for q in w_plies)
            ev["ctrl_move_distance"] = ctrl_dist
            if ctrl is not None:
                ev["ctrl_phase"] = ctrl[0]
                cb, ca, _, _, c_plies = ctrl[2]
                if forcing is not None:
                    ci = ctrl[1]
                    ev["ctrl_quiet"] = not any(forcing[q] for q in o_plies[ci:ci + L] + c_plies)
                ev["ctrl_before_rel"] = float(np.mean(cb))
                ev["ctrl_after_rel"] = float(np.mean(ca))
                ev["ctrl_delta_rel"] = ev["ctrl_after_rel"] - ev["ctrl_before_rel"]
                for k in range(p.window):
                    ev[f"cb{p.window - k}"] = cb[k]
                    ev[f"ca{k + 1}"] = ca[k]
            events.append(ev)
    return events


def process_block(mode, path, rg, params_dict, sample=None):
    """Worker: one 20,000-game block -> (DataFrame of events, games processed)."""
    p = Params(**params_dict)
    df = parallel.read_block(path, rg, columns=COLUMNS, sample=sample)
    df["format"] = C.MODE_TO_FORMAT[mode]
    out = []
    for g in df.to_dict("records"):
        out.extend(game_events(g, p))
    return pd.DataFrame(out), len(df)


def add_groups(ev):
    ev["rating_group"] = pd.cut(ev["reactor_elo"], RATING_BINS, labels=RATING_LABELS, right=False)
    ev["provisional"] = ev["reactor_rating_diff"].abs() > C.PROVISIONAL_DIFF
    ev["did"] = ev["delta_rel"] - ev["ctrl_delta_rel"]  # difference-in-differences
    ev["before_gap"] = ev["before_rel"] - ev["ctrl_before_rel"]  # matching quality (0 = perfect)
    return ev


def extract(params=Params(), modes=None, sample_per_block=None, workers=None, desc="pace events"):
    """Run game_events over every block of every format, in parallel, with a progress bar.

    sample_per_block: random sample of games from each 20,000-game block (None = all games).
    Returns (events DataFrame, games processed per format).
    """
    tasks = parallel.blocks(modes)
    if not tasks:
        raise FileNotFoundError(f"No parsed data under {C.PARSED} - run 01_parse_pgn first.")
    parts, games = [], {}

    def collect(task, df, n):
        games[task[0]] = games.get(task[0], 0) + n
        if len(df):
            parts.append(df)

    parallel.run(process_block, tasks, desc, workers=workers, on_result=collect,
                 params_dict=asdict(params), sample=sample_per_block)
    ev = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()
    return (add_groups(ev) if len(ev) else ev), games

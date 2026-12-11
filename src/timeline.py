"""
Build the player timeline: one row per (player, game), sorted by time for each player.

Used by notebooks/05_player_timelines.ipynb; read by 06-09 through `load()`.

Each game becomes two rows (White's view and Black's view). For every row the
player's previous and next game are attached, which gives:

- immediate rematch:  the player's next game is against the same opponent and
                      starts within REMATCH_GAP_MIN minutes of this game ending
- sessions:           a gap of more than SESSION_GAP_MIN minutes starts a new session
- streaks:            the run of identical results (W / L / D) just before this game,
                      over all games and within the current session
- opening history:    how often the player had already played this opening family
                      with this colour before this game
"""
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from pandas.api.types import union_categoricals

import config as C
import board_features as bf

try:
    from tqdm.auto import tqdm
except ImportError:  # pragma: no cover
    tqdm = None

OUT = C.FEATURES / "timeline.parquet"

GAME_COLS = ["game_id", "utc_datetime", "white", "black", "result", "white_elo", "black_elo",
             "white_rating_diff", "black_rating_diff", "eco", "opening_family", "termination",
             "n_plies", "base_s", "inc_s"]
GAME_CATS = ["white", "black", "result", "eco", "opening_family", "termination"]
BOARD_COLS = ["game_id", "end_type", "duration_s", "final_diff", "max_adv_white", "max_adv_black",
              "white_queen_lost_move", "black_queen_lost_move", "white_queen_lost_net", "black_queen_lost_net",
              "white_final_clock_frac", "black_final_clock_frac", "white_low_time_share", "black_low_time_share",
              "white_median_move_s", "black_median_move_s", "endgame_move"]


class Steps:
    def __init__(self, names):
        self.names = names
        self.bar = tqdm(total=len(names), desc="building timeline", unit="step") if tqdm else None
        self.i = 0

    def next(self):
        if self.bar:
            self.bar.set_postfix_str(self.names[self.i])
            self.bar.update(1)
        else:
            print(f"[{self.i + 1}/{len(self.names)}] {self.names[self.i]}")
        self.i += 1

    def close(self):
        if self.bar:
            self.bar.close()


def load_games():
    parts = []
    files = [(m, f) for m in C.MODES for f in C.part_files(m)]
    it = tqdm(files, desc="loading parsed games", unit="file") if tqdm else files
    for m, f in it:
        d = pq.read_table(f, columns=GAME_COLS, read_dictionary=GAME_CATS).to_pandas()
        d["format"] = C.MODE_TO_FORMAT[m]
        parts.append(d)
    games = pd.concat([p.drop(columns=GAME_CATS) for p in parts], ignore_index=True)
    for c in GAME_CATS:
        games[c] = union_categoricals([p[c] for p in parts], ignore_order=True)
    del parts
    players = games.white.cat.categories.union(games.black.cat.categories)
    games["white"] = games.white.cat.set_categories(players)
    games["black"] = games.black.cat.set_categories(players)
    games["format"] = pd.Categorical(games["format"], C.FORMATS)
    return games


def _runs(keys_change, values):
    """Run length of identical consecutive `values`, restarting where keys_change is True.
    Returns the length of the run up to and including each row."""
    change = keys_change | (values != np.roll(values, 1))
    change[0] = True
    run_id = np.cumsum(change)
    first = np.flatnonzero(change)
    return np.arange(len(values)) - first[run_id - 1] + 1


def downcast(df):
    """Halve memory: float64 -> float32, int64 -> int32 (values here fit easily)."""
    for c in df.columns:
        dt = df[c].dtype
        if dt == "float64":
            df[c] = df[c].astype("float32")
        elif dt == "int64":
            df[c] = df[c].astype("int32")
    return df


def build(rematch_gap_min=C.REMATCH_GAP_MIN, session_gap_min=C.SESSION_GAP_MIN):
    steps = Steps(["join board features", "one row per player", "sort by player and time",
                   "previous / next game", "rematches", "sessions", "streaks",
                   "opening history", "expected score", "save"])
    games = load_games()
    board = bf.load(columns=BOARD_COLS)
    if len(board) == 0:
        raise FileNotFoundError("No board features found - run 04_board_features first.")
    board = board.drop(columns="format")
    games = games.merge(board, on="game_id", how="left")
    del board
    games["duration_s"] = games["duration_s"].fillna(0)
    games["end_utc"] = games.utc_datetime + pd.to_timedelta(games.duration_s, unit="s")
    steps.next()

    def side(color):
        o = "black" if color == "white" else "white"
        win = "1-0" if color == "white" else "0-1"
        res = np.where(games.result == "1/2-1/2", "D", np.where(games.result == win, "W", "L"))
        sign = 1 if color == "white" else -1
        return pd.DataFrame({
            "player": games[color], "opponent": games[o], "color": color,
            "game_id": games.game_id, "format": games["format"],
            "start": games.utc_datetime, "end": games.end_utc,
            "elo": games[f"{color}_elo"], "opp_elo": games[f"{o}_elo"],
            "rating_diff": games[f"{color}_rating_diff"],
            "result": res, "score": np.where(res == "W", 1.0, np.where(res == "D", 0.5, 0.0)),
            "termination": games.termination, "end_type": games.end_type,
            "n_plies": games.n_plies, "base_s": games.base_s, "inc_s": games.inc_s,
            "eco": games.eco, "opening_family": games.opening_family,
            "own_max_adv": games[f"max_adv_{color}"], "opp_max_adv": games[f"max_adv_{o}"],
            "own_final_material": sign * games.final_diff,
            "own_queen_lost_move": games[f"{color}_queen_lost_move"],
            "own_queen_lost_net": games[f"{color}_queen_lost_net"],
            "opp_queen_lost_move": games[f"{o}_queen_lost_move"],
            "opp_queen_lost_net": games[f"{o}_queen_lost_net"],
            "own_final_clock_frac": games[f"{color}_final_clock_frac"],
            "opp_final_clock_frac": games[f"{o}_final_clock_frac"],
            "own_low_time_share": games[f"{color}_low_time_share"],
            "own_median_move_s": games[f"{color}_median_move_s"],
            "endgame_move": games.endgame_move,
        })

    tl = pd.concat([side("white"), side("black")], ignore_index=True)
    del games
    tl = downcast(tl)
    tl["game_id"] = tl["game_id"].astype("category")
    tl["result"] = tl["result"].astype("category")
    tl["color"] = tl["color"].astype("category")
    steps.next()

    tl = tl.sort_values(["player", "start", "game_id"], kind="mergesort").reset_index(drop=True)
    pcode = tl["player"].cat.codes.to_numpy()
    new_player = np.r_[True, pcode[1:] != pcode[:-1]]
    last_of_player = np.r_[pcode[1:] != pcode[:-1], True]
    tl["game_no"] = tl.groupby("player", observed=True).cumcount() + 1
    tl["player_games"] = tl.groupby("player", observed=True)["game_no"].transform("max")
    steps.next()

    def shift(col, k):
        s = tl[col].shift(-k) if k > 0 else tl[col].shift(-k)
        mask = last_of_player if k > 0 else new_player
        return s.where(~mask)

    tl["next_opponent_code"] = pd.Series(tl["opponent"].cat.codes).shift(-1).where(~last_of_player)
    tl["next_start"] = shift("start", 1)
    tl["next_format"] = shift("format", 1)
    tl["next_game_id"] = shift("game_id", 1)
    tl["next_score"] = shift("score", 1)
    tl["prev_end"] = shift("end", -1)
    tl["prev_result"] = shift("result", -1)
    tl["prev_opponent_code"] = pd.Series(tl["opponent"].cat.codes).shift(1).where(~new_player)
    tl["gap_after_min"] = (tl.next_start - tl.end).dt.total_seconds() / 60
    tl["gap_before_min"] = (tl.start - tl.prev_end).dt.total_seconds() / 60
    steps.next()

    same_opp = tl.next_opponent_code == tl["opponent"].cat.codes
    tl["next_same_opponent"] = same_opp & tl.next_opponent_code.notna()
    tl["immediate_rematch"] = tl.next_same_opponent & (tl.gap_after_min <= rematch_gap_min)
    tl["is_rematch_game"] = (tl.prev_opponent_code == tl["opponent"].cat.codes) & (tl.gap_before_min <= rematch_gap_min)
    tl = tl.drop(columns=["next_opponent_code", "prev_opponent_code"])
    steps.next()

    new_session = new_player | (tl.gap_before_min > session_gap_min).to_numpy()
    tl["session_id"] = np.cumsum(new_session)
    tl["game_in_session"] = tl.groupby("session_id").cumcount() + 1
    tl["session_games"] = tl.groupby("session_id")["game_in_session"].transform("max")
    tl["last_in_session"] = tl.game_in_session == tl.session_games
    steps.next()

    res = tl["result"].cat.codes.to_numpy()
    run_all = _runs(new_player, res)
    run_sess = _runs(new_session, res)
    # streak BEFORE this game = run that ended with the previous game
    prev_res = pd.Series(tl["result"].astype(str)).shift(1)
    tl["streak_type_before"] = prev_res.where(~new_player)
    tl["streak_len_before"] = pd.Series(run_all).shift(1).where(~new_player).fillna(0).astype(int)
    tl["session_streak_type_before"] = prev_res.where(~new_session)
    tl["session_streak_len_before"] = pd.Series(run_sess).shift(1).where(~new_session).fillna(0).astype(int)
    steps.next()

    tl["prior_games_color"] = tl.groupby(["player", "color"], observed=True).cumcount()
    tl["prior_same_opening_color"] = tl.groupby(["player", "color", "opening_family"], observed=True).cumcount()
    tl["prior_distinct_openings_color"] = (
        tl.assign(_first=tl.prior_same_opening_color == 0)
          .groupby(["player", "color"], observed=True)["_first"].cumsum() - (tl.prior_same_opening_color == 0))
    steps.next()

    tl["expected"] = C.elo_expected(tl.elo, tl.opp_elo)
    tl["score_minus_expected"] = tl.score - tl.expected
    tl["rating_group"] = C.rating_group(tl.elo)
    tl["provisional"] = tl.rating_diff.abs() > C.PROVISIONAL_DIFF
    for c in ["streak_type_before", "session_streak_type_before", "prev_result", "next_format"]:
        tl[c] = tl[c].astype("category")
    steps.next()

    tl = downcast(tl)
    tl.to_parquet(OUT, index=False)
    steps.next()
    steps.close()
    return tl


def load(columns=None):
    if not OUT.exists():
        raise FileNotFoundError(f"{OUT} not found - run 05_player_timelines first.")
    tl = pd.read_parquet(OUT, columns=columns)
    if "format" in tl:
        tl["format"] = pd.Categorical(tl["format"].astype(str), C.FORMATS)
    if "rating_group" in tl:
        tl["rating_group"] = pd.Categorical(tl["rating_group"].astype(str), C.RATING_LABELS)
    return tl

"""
Replay every game with python-chess and extract per-game board and time features.

Used by notebooks/04_board_features.ipynb. Each 20,000-game block is written to
data/features/board/<mode>/<part>-rg<k>.parquet as soon as it is done, so an
interrupted run resumes where it stopped.

Features per game
-----------------
material_diff          list: White material minus Black material after each half-move
                       (pawn 1, knight 3, bishop 3, rook 5, queen 9)
final_diff             material_diff at the end of the game
max_adv_white/black    largest material lead each side held after the opponent's reply
                       (so the brief lead in the middle of an exchange doesn't count)
white/black_queen_lost_move   move number at which that side first had no queen (None = never)
white/black_queen_lost_net    that side's material balance 2 half-moves after losing the queen
                       (around 0 = a queen trade; <= -5 = the queen was really lost)
endgame_move           first move number with <= 26 points of non-pawn material on the board
                       (both sides together, kings excluded; start position = 62)
end_type               checkmate | resignation | timeout | timeout_draw | stalemate |
                       insufficient_material | repetition | fifty_moves | draw_agreed | unknown
n_captures, n_checks
duration_s             sum of all move times (approximate game length in seconds)
white/black_final_clock_frac   clock left at the end as a share of the base time
white/black_low_time_share     share of that side's moves made with < 10% of base time left
white/black_median_move_s      median time per move (first untimed move excluded)
legal                  False if a move could not be replayed (should never happen)
"""
from pathlib import Path

import numpy as np
import pandas as pd
import chess

import config as C
import parallel

VALUES = {chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3, chess.ROOK: 5, chess.QUEEN: 9, chess.KING: 0}
NONPAWN_START = 62
ENDGAME_NONPAWN = 26
COLUMNS = ["game_id", "result", "termination", "base_s", "inc_s", "moves_san", "clocks_s", "move_times_s"]
OUT = C.FEATURES / "board"


def replay(g):
    moves = g["moves_san"]
    board = chess.Board()
    diff = 0
    nonpawn = NONPAWN_START
    queens = {chess.WHITE: 1, chess.BLACK: 1}
    q_lost_ply = {chess.WHITE: None, chess.BLACK: None}
    endgame_ply = None
    diffs = []
    caps = checks = 0
    legal = True
    for ply, san in enumerate(moves):
        try:
            mv = board.parse_san(san)
        except Exception:
            legal = False
            break
        mover = board.turn
        sign = 1 if mover == chess.WHITE else -1
        if board.is_capture(mv):
            caps += 1
            if board.is_en_passant(mv):
                captured = chess.PAWN
            else:
                captured = board.piece_type_at(mv.to_square)
            diff += sign * VALUES[captured]
            if captured != chess.PAWN:
                nonpawn -= VALUES[captured]
            if captured == chess.QUEEN:
                queens[not mover] -= 1
                if queens[not mover] == 0 and q_lost_ply[not mover] is None:
                    q_lost_ply[not mover] = ply
        if mv.promotion:
            diff += sign * (VALUES[mv.promotion] - 1)
            nonpawn += VALUES[mv.promotion]
            if mv.promotion == chess.QUEEN:
                queens[mover] += 1
        if "+" in san or "#" in san:
            checks += 1
        board.push(mv)
        diffs.append(diff)
        if endgame_ply is None and nonpawn <= ENDGAME_NONPAWN:
            endgame_ply = ply
    return board, diffs, q_lost_ply, endgame_ply, caps, checks, legal


def end_type(board, result, termination, legal):
    if not legal:
        return "unknown"
    draw = result == "1/2-1/2"
    if termination == "Time forfeit":
        return "timeout_draw" if draw else "timeout"
    if board.is_checkmate():
        return "checkmate"
    if draw:
        if board.is_stalemate():
            return "stalemate"
        if board.is_insufficient_material():
            return "insufficient_material"
        if board.is_repetition(3):
            return "repetition"
        if board.is_fifty_moves():
            return "fifty_moves"
        return "draw_agreed"
    if result in ("1-0", "0-1"):
        return "resignation"
    return "unknown"


def game_features(g):
    board, diffs, q_lost, eg_ply, caps, checks, legal = replay(g)
    n = len(diffs)

    def q_move(color):
        p = q_lost[color]
        return None if p is None else p // 2 + 1

    def q_net(color):
        p = q_lost[color]
        if p is None or not diffs:
            return None
        d = diffs[min(p + 2, n - 1)]
        return d if color == chess.WHITE else -d

    out = {
        "game_id": g["game_id"],
        "legal": legal,
        "material_diff": diffs,
        "final_diff": diffs[-1] if diffs else 0,
        # largest lead that still held after the opponent's reply (ignores the
        # temporary lead in the middle of an exchange, before the recapture)
        "max_adv_white": max([0] + [min(a, b) for a, b in zip(diffs, diffs[1:])]),
        "max_adv_black": max([0] + [min(-a, -b) for a, b in zip(diffs, diffs[1:])]),
        "white_queen_lost_move": q_move(chess.WHITE),
        "black_queen_lost_move": q_move(chess.BLACK),
        "white_queen_lost_net": q_net(chess.WHITE),
        "black_queen_lost_net": q_net(chess.BLACK),
        "endgame_move": None if eg_ply is None else eg_ply // 2 + 1,
        "end_type": end_type(board, g["result"], g["termination"], legal),
        "n_captures": caps,
        "n_checks": checks,
    }

    mt, clk, base = g["move_times_s"], g["clocks_s"], g["base_s"]
    if mt is not None and clk is not None and len(mt) and base:
        mt = np.asarray(mt, dtype=float)
        clk = np.asarray(clk, dtype=float)
        out["duration_s"] = float(mt.sum())
        for side, s in (("white", 0), ("black", 1)):
            c = clk[s::2]
            t = mt[s::2][1:]  # skip the untimed first move
            out[f"{side}_final_clock_frac"] = float(c[-1] / base) if len(c) else None
            out[f"{side}_low_time_share"] = float((c < 0.1 * base).mean()) if len(c) else None
            out[f"{side}_median_move_s"] = float(np.median(t)) if len(t) else None
    return out


def out_path(mode, path, rg):
    return OUT / mode / f"{Path(path).stem}-rg{rg:03d}.parquet"


def process_block(mode, path, rg, sample=None, overwrite=False):
    """Worker: replay one block and write its features. Returns (written?, games)."""
    dst = out_path(mode, path, rg)
    if dst.exists() and not overwrite:
        return False, 0
    df = parallel.read_block(path, rg, columns=COLUMNS, sample=sample)
    feats = pd.DataFrame([game_features(g) for g in df.to_dict("records")])
    feats["material_diff"] = feats["material_diff"].map(lambda x: np.asarray(x, dtype=np.int16))
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_suffix(".tmp")
    feats.to_parquet(tmp, index=False)
    tmp.replace(dst)  # atomic: a half-written file never looks finished
    return True, len(df)


def run(modes=None, sample=None, overwrite=False, workers=None):
    tasks = parallel.blocks(modes)
    if not tasks:
        raise FileNotFoundError(f"No parsed data under {C.PARSED} - run 01_parse_pgn first.")
    todo = [t for t in tasks if overwrite or not out_path(t[0], t[1], t[2]).exists()]
    print(f"{len(tasks)} blocks in total, {len(tasks) - len(todo)} already done, {len(todo)} to process")
    if todo:
        parallel.run(process_block, todo, "replaying games", workers=workers,
                     on_result=lambda task, res, n: None, sample=sample, overwrite=overwrite)
    return len(todo)


def load(columns=None, modes=None):
    """Load the board features for the given modes (adds a `format` column)."""
    import pyarrow.parquet as pq
    parts = []
    for m in (modes or C.MODES):
        files = sorted((OUT / m).glob("*.parquet"))
        if not files:
            continue
        d = pd.concat([pq.read_table(f, columns=columns).to_pandas() for f in files], ignore_index=True)
        d["format"] = C.MODE_TO_FORMAT[m]
        parts.append(d)
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()

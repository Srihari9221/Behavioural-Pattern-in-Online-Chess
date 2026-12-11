"""
Stream a Lichess PGN file into a per-game Parquet dataset.

One row per game: headers, SAN move list, clock after every ply (seconds),
and time spent on every ply (seconds, increment-adjusted).

Designed for multi-GB files: reads line by line, writes Parquet in chunks of
200,000 games (row groups of 20,000 so later steps can process small slices
in parallel), never loads the whole file into memory. Uses regular
expressions instead of python-chess for speed.

Used by notebooks/01_parse_pgn.ipynb:
    import parse_pgn
    parse_pgn.run_all()             # all three files in data/raw -> data/parsed
    parse_pgn.run_all(limit=1000)   # quick test -> data/parsed_test
"""
import argparse
import calendar
import os
import re
import sys
import time

import pyarrow as pa
import pyarrow.parquet as pq

try:
    from tqdm.auto import tqdm
except ImportError:  # fallback: plain text updates
    tqdm = None

HEADER_RE = re.compile(r'^\[(\w+) "(.*)"\]\s*$')
CLK_RE = re.compile(r"\[%clk (\d+):(\d{2}):(\d{2})\]")
COMMENT_RE = re.compile(r"\{[^}]*\}")
MOVENUM_RE = re.compile(r"\d+\.(\.\.)?")
NAG_RE = re.compile(r"[?!]+")
RESULTS = {"1-0", "0-1", "1/2-1/2", "*"}
ROW_GROUP = 20_000  # games per row group inside each part file

SCHEMA = pa.schema([
    ("game_id", pa.string()),
    ("event", pa.string()),
    ("format", pa.string()),            # Blitz / Rapid / Classical / ...
    ("utc_datetime", pa.timestamp("s")),
    ("white", pa.string()),
    ("black", pa.string()),
    ("result", pa.string()),            # 1-0 / 0-1 / 1/2-1/2
    ("white_elo", pa.int32()),
    ("black_elo", pa.int32()),
    ("white_rating_diff", pa.int32()),
    ("black_rating_diff", pa.int32()),
    ("eco", pa.string()),
    ("opening", pa.string()),
    ("opening_family", pa.string()),    # text before the first ':'
    ("time_control", pa.string()),
    ("base_s", pa.int32()),
    ("inc_s", pa.int32()),
    ("termination", pa.string()),
    ("n_plies", pa.int32()),
    ("ends_in_mate", pa.bool_()),
    ("has_eval", pa.bool_()),
    ("has_clock", pa.bool_()),
    ("moves_san", pa.list_(pa.string())),
    ("clocks_s", pa.list_(pa.int32())),     # clock remaining after each ply
    ("move_times_s", pa.list_(pa.int32())), # time spent on each ply
])


def to_int(x):
    try:
        return int(x)
    except (TypeError, ValueError):
        return None


def parse_tc(tc):
    if tc and "+" in tc:
        b, i = tc.split("+", 1)
        return to_int(b), to_int(i)
    return None, None


def move_times(clocks, base, inc):
    """Time spent per ply. Ply i's previous clock for the same player is
    clocks[i-2]; for each player's first move it is the base time.
    Lichess adds the increment after the move, so spent = prev - now + inc."""
    if base is None or inc is None:
        return None
    out = []
    for i, c in enumerate(clocks):
        prev = clocks[i - 2] if i >= 2 else base
        out.append(max(prev - c + inc, 0))
    return out


def build_row(h, movetext):
    has_clock = "%clk" in movetext
    clocks = [int(a) * 3600 + int(b) * 60 + int(c) for a, b, c in CLK_RE.findall(movetext)]
    stripped = COMMENT_RE.sub(" ", movetext)
    tokens = []
    for tok in stripped.split():
        if tok in RESULTS:
            continue
        tok = MOVENUM_RE.sub("", tok)
        tok = NAG_RE.sub("", tok)
        if tok:
            tokens.append(tok)
    base, inc = parse_tc(h.get("TimeControl"))
    # Only keep clocks if one per move (guards against malformed games)
    if has_clock and len(clocks) != len(tokens):
        clocks = clocks[: len(tokens)] if len(clocks) > len(tokens) else []
        has_clock = bool(clocks) and len(clocks) == len(tokens)
    dt = None
    if h.get("UTCDate") and h.get("UTCTime"):
        try:
            dt = time.strptime(h["UTCDate"] + " " + h["UTCTime"], "%Y.%m.%d %H:%M:%S")
            dt = calendar.timegm(dt)
        except ValueError:
            dt = None
    event = h.get("Event", "")
    fmt = event.replace("Rated ", "").replace("Casual ", "").replace(" game", "").strip()
    opening = h.get("Opening")
    site = h.get("Site", "")
    return {
        "game_id": site.rsplit("/", 1)[-1] if site else None,
        "event": event,
        "format": fmt,
        "utc_datetime": dt,
        "white": h.get("White"),
        "black": h.get("Black"),
        "result": h.get("Result"),
        "white_elo": to_int(h.get("WhiteElo")),
        "black_elo": to_int(h.get("BlackElo")),
        "white_rating_diff": to_int(h.get("WhiteRatingDiff")),
        "black_rating_diff": to_int(h.get("BlackRatingDiff")),
        "eco": h.get("ECO"),
        "opening": opening,
        "opening_family": opening.split(":")[0].strip() if opening else None,
        "time_control": h.get("TimeControl"),
        "base_s": base,
        "inc_s": inc,
        "termination": h.get("Termination"),
        "n_plies": len(tokens),
        "ends_in_mate": bool(tokens) and tokens[-1].endswith("#"),
        "has_eval": "%eval" in movetext,
        "has_clock": has_clock,
        "moves_san": tokens,
        "clocks_s": clocks if has_clock else None,
        "move_times_s": move_times(clocks, base, inc) if has_clock else None,
    }


def iter_games(path, progress=None):
    """Yield (headers, movetext) per game. Calls progress(nbytes) as bytes are read."""
    headers, moves, in_moves = {}, [], False
    pending = 0
    with open(path, "rb") as f:
        for raw in f:
            pending += len(raw)
            if progress and pending >= 1 << 20:  # report every ~1 MB
                progress(pending)
                pending = 0
            line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
            if line.startswith("["):
                if in_moves:  # new game starts
                    yield headers, " ".join(moves)
                    headers, moves, in_moves = {}, [], False
                m = HEADER_RE.match(line)
                if m:
                    headers[m.group(1)] = m.group(2)
            elif line.strip():
                in_moves = True
                moves.append(line)
        if progress and pending:
            progress(pending)
        if headers:
            yield headers, " ".join(moves)


def flush(rows, out_dir, part):
    table = pa.Table.from_pylist(rows, schema=SCHEMA)
    pq.write_table(table, os.path.join(out_dir, f"part-{part:05d}.parquet"),
                   compression="zstd", row_group_size=ROW_GROUP)


import config as C

MODES = C.MODES  # classical, rapid, blitz (smallest first)


def parse_file(input_path, out_dir, chunk=200_000, limit=None, label=None, update_every=10_000):
    os.makedirs(out_dir, exist_ok=True)
    # clear old part files so a rerun doesn't mix old and new output
    for f in os.listdir(out_dir):
        if f.startswith("part-") and f.endswith(".parquet"):
            os.remove(os.path.join(out_dir, f))
    label = label or os.path.basename(input_path)
    size = os.path.getsize(input_path)
    t0 = time.time()

    bar, read = None, [0]
    if tqdm is not None:
        bar = tqdm(total=size, unit="B", unit_scale=True, unit_divisor=1024,
                   desc=label, dynamic_ncols=True, mininterval=1.0)

    def on_bytes(nb):
        read[0] += nb

    def update(n):
        rate = n / max(time.time() - t0, 1e-9)
        if bar is not None:
            bar.update(read[0] - bar.n)
            bar.set_postfix_str(f"{n:,} games | {rate:,.0f} games/s")
        else:
            print(f"{label}: {n:,} games | {read[0] / size:6.1%} of file | {rate:,.0f} games/s", flush=True)

    rows, part, n = [], 0, 0
    for h, mt in iter_games(input_path, on_bytes):
        rows.append(build_row(h, mt))
        n += 1
        if n % update_every == 0:
            update(n)
        if len(rows) >= chunk:
            flush(rows, out_dir, part)
            part += 1
            rows = []
        if limit and n >= limit:
            break
    if rows:
        flush(rows, out_dir, part)
    if bar is not None:
        if not limit:
            read[0] = size
        update(n)
        bar.close()
    msg = f"Done: {label} - {n:,} games in {time.time() - t0:,.0f}s -> {out_dir}"
    print(msg, flush=True)
    return n


def run_all(raw_dir=None, out_root=None, limit=None, chunk=200_000, update_every=10_000):
    """Parse all three files. raw_dir defaults to data/raw, out_root to data/parsed
    (data/parsed_test when limit is given)."""
    raw_dir = raw_dir or C.RAW
    out_root = out_root or (C.DATA / "parsed_test" if limit else C.PARSED)
    paths = {m: os.path.join(raw_dir, f"lichess_{m}_upto_june15_2018.pgn") for m in MODES}
    missing = [p for p in paths.values() if not os.path.exists(p)]
    if missing:
        print("Not found:\n  " + "\n  ".join(str(p) for p in missing))
        print("Put the three PGN files in data/raw (00_setup moves them there if they are in the project or Downloads folder).")
        return None
    counts = {}
    for i, m in enumerate(MODES, 1):
        counts[m] = parse_file(paths[m], os.path.join(out_root, m), chunk, limit,
                               label=f"[{i}/{len(MODES)}] {m}", update_every=update_every)
    print(f"\nAll done. Output in {out_root}")
    for m, c in counts.items():
        print(f"  {m:<10} {c:>12,} games")
    return counts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input", nargs="?", help="single PGN file (omit to parse all three in data/raw)")
    ap.add_argument("out_dir", nargs="?")
    ap.add_argument("--chunk", type=int, default=200_000)
    ap.add_argument("--limit", type=int, default=None, help="stop after N games per file (for testing)")
    ap.add_argument("--every", type=int, default=10_000, help="progress update interval in games")
    a = ap.parse_args()
    if a.input:
        if not a.out_dir:
            ap.error("give OUTPUT_DIR when parsing a single file")
        parse_file(a.input, a.out_dir, a.chunk, a.limit, update_every=a.every)
        return 0
    return 0 if run_all(limit=a.limit, chunk=a.chunk, update_every=a.every) else 1


if __name__ == "__main__":
    sys.exit(main())

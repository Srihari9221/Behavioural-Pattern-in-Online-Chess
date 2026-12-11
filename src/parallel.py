"""
Run a function over every 20,000-game block of the parsed data, in parallel,
with a progress bar.

The parsed Parquet files (from 01) are split into row groups of 20,000 games.
Each (file, row group) pair is one "block" and one task for a worker process.
Worker functions must live in a module under src/ (not in a notebook) so that
Windows can start them in separate processes.
"""
import os
from concurrent.futures import ProcessPoolExecutor, as_completed

import pyarrow.parquet as pq

import config as C

try:
    from tqdm.auto import tqdm
except ImportError:  # pragma: no cover
    tqdm = None


def blocks(modes=None, root=None):
    """List of (mode, part_file, row_group_index, n_games) for the parsed data."""
    out = []
    for m in (modes or C.MODES):
        for f in C.part_files(m, root):
            meta = pq.ParquetFile(f).metadata
            for rg in range(meta.num_row_groups):
                out.append((m, str(f), rg, meta.row_group(rg).num_rows))
    return out


def read_block(path, rg, columns=None, sample=None):
    """Read one block as a DataFrame; optionally a random sample of `sample` games."""
    df = pq.ParquetFile(path).read_row_group(rg, columns=columns).to_pandas()
    if sample and len(df) > sample:
        df = df.sample(n=sample, random_state=rg)
    return df


def default_workers():
    return max(1, (os.cpu_count() or 2) - 1)


def run(func, tasks, desc, workers=None, unit="block", on_result=None, **kwargs):
    """Call func(mode, path, rg, **kwargs) for each task in parallel.

    Shows a progress bar (percentage of blocks done, games processed).
    func must return (result, n_games). Returns list of results unless
    on_result is given, in which case on_result(task, result, n_games) is called instead.
    """
    workers = workers or default_workers()
    results = []
    games = 0
    bar = tqdm(total=len(tasks), desc=desc, unit=unit) if tqdm else None
    with ProcessPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(func, m, p, rg, **kwargs): (m, p, rg, n) for m, p, rg, n in tasks}
        for fut in as_completed(futs):
            res, n = fut.result()
            games += n
            if on_result:
                on_result(futs[fut], res, n)
            else:
                results.append(res)
            if bar:
                bar.update(1)
                bar.set_postfix_str(f"{games:,} games")
    if bar:
        bar.close()
    return results

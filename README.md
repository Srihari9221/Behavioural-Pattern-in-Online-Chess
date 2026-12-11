# Behavioural Patterns in Online Chess: Rematches, Pace, and Opening Choice

**Sri Hari Soundar Jayapal** · SI 671 Data Mining: Methods and Applications · Fall 2026 · University of Michigan

This repository holds the code and results of my SI 671 project. I study how players behave around their games in **5,928,795 rated Lichess games** played by **262,977 players** between 31 May and 15 June 2018. I look at whether they seek a rematch, how they react to the opponent's pace, and which openings they choose.

Every notebook is saved with the outputs of the full run, so all results, tables and figures can be viewed here on GitHub without running anything. Every figure is also saved as a PNG under [`results/`](results).

---

## Research questions and main findings

| | Question | Method | Main finding |
|---|---|---|---|
| **RQ1** | Which circumstances of a loss are associated with an immediate rematch? | Apriori association rules | Rematches follow momentum. A loss that was already part of a rematch has about **2.6×** the usual rematch rate (16%). In-game events change it by only 20% to 40%. |
| **RQ2** | Do players change their thinking time after the opponent plays three unusually fast moves? | Matched difference-in-differences on move times | Players think **0.75 to 0.96 median move times less** than in matched control stretches, in every format, phase and rating group. |
| **RQ3** | Do winning or losing streaks change how often players choose an opening they have not played before? | Sequential pattern mining, logistic and within-player regression | Loss streaks raise the share of unfamiliar openings by **+0.69 percentage points** within the same player. Win streaks have no reliable effect. |

Rematching is also a stable personal habit (week-to-week correlation 0.74), while the pace reaction is shared by almost everyone (0.07). Rematches can be predicted with a ROC AUC of 0.83, revenge rematches make no difference to results, and an unfamiliar opening costs about 0.47 percentage points of score. All main conclusions keep their direction in a robustness study of every definition used.

<p align="center">
<img src="results/03_pace_analysis/figures/event_study_by_format.png" width="900" alt="Reactor's thinking time around an opponent's fast run, compared with matched control stretches">
</p>
<p align="center"><i>RQ2: after an opponent's fast run (blue), players stay near their usual pace, while in matched control stretches (orange) they slow down to about twice their usual move time.</i></p>

<p align="center">
<img src="results/07_openings_streaks/figures/dose_response.png" width="900" alt="Share of unfamiliar openings by the length of a winning or losing streak">
</p>
<p align="center"><i>RQ3: the share of unfamiliar openings rises with the length of a losing streak.</i></p>

---

## Where to look

| What | Where |
|---|---|
| All results on one page (headline numbers, methods summaries, tables, figures) | [`results/report_pack.html`](results/report_pack.html), best opened in a browser after downloading |
| Notebooks with saved outputs | [`notebooks/`](notebooks) |
| Result tables (CSV) and figures (PNG) | [`results/<notebook>/tables/`](results) and [`results/<notebook>/figures/`](results) |
| Source code used by the notebooks | [`src/`](src) |

| # | Notebook | Purpose |
|---|---|---|
| 00 | [`00_setup`](notebooks/00_setup.ipynb) | Checks packages, creates folders, locates the raw PGN files |
| 01 | [`01_parse_pgn`](notebooks/01_parse_pgn.ipynb) | Parses the PGN files into one row per game (moves, clocks, time per move) |
| 02 | [`02_descriptive_overview`](notebooks/02_descriptive_overview.ipynb) | Describes the dataset: games, players, ratings, time controls, results |
| 03 | [`03_pace_analysis`](notebooks/03_pace_analysis.ipynb) | **RQ2**: thinking time after fast opponent moves |
| 04 | [`04_board_features`](notebooks/04_board_features.ipynb) | Replays every game with python-chess: material, queen blunders, endgames |
| 05 | [`05_player_timelines`](notebooks/05_player_timelines.ipynb) | Each player's games in time order: rematches, sessions, streaks, opening history |
| 06 | [`06_rematch_apriori`](notebooks/06_rematch_apriori.ipynb) | **RQ1**: association rules for rematches |
| 07 | [`07_openings_streaks`](notebooks/07_openings_streaks.ipynb) | **RQ3**: streaks and unfamiliar openings |
| 08 | [`08_player_clustering`](notebooks/08_player_clustering.ipynb) | Player types with k-means |
| 09 | [`09_tilt_sessions`](notebooks/09_tilt_sessions.ipynb) | Performance after losses and within sessions (tilt) |
| 10 | [`10_outcomes_and_prediction`](notebooks/10_outcomes_and_prediction.ipynb) | Revenge rematches, cost of unfamiliar openings, rematch prediction, time use |
| 11 | [`11_robustness`](notebooks/11_robustness.ipynb) | Robustness of every conclusion to the definitions used; out-of-sample player types |
| 12 | [`12_report_pack`](notebooks/12_report_pack.ipynb) | Collects all results into one HTML page |

---

## Data

The analysis uses rated standard games from the [Lichess open database](https://database.lichess.org) (June 2018 export). Games that started between 31 May 2018 22:00 and 15 June 2018 23:59 UTC are kept and split by the Lichess format label into three PGN files. These raw files (about 12.9 GB) are hosted on Hugging Face:

**[huggingface.co/datasets/Srihari9221/Behavioural-Patterns-in-Online-Chess](https://huggingface.co/datasets/Srihari9221/Behavioural-Patterns-in-Online-Chess)**

| File | Size |
|---|---|
| `lichess_classical_upto_june15_2018.pgn` | 0.68 GB |
| `lichess_rapid_upto_june15_2018.pgn` | 3.08 GB |
| `lichess_blitz_upto_june15_2018.pgn` | 9.18 GB |

To download them into `data/raw/`:

```
pip install -U huggingface_hub
hf download Srihari9221/Behavioural-Patterns-in-Online-Chess --repo-type dataset --local-dir data/raw
```

The intermediate data in `data/parsed/` and `data/features/` is not uploaded because of storage size limits. Running the notebooks rebuilds it from the raw files.

## Re-running the analysis

1. Download the three PGN files into `data/raw/` (see above).
2. Install the packages: `pip install -r requirements.txt`
3. Start Jupyter from the project folder: `jupyter lab`
4. Run the notebooks in order from 00 to 12. Each notebook saves its tables and figures to `results/<notebook>/`.

## Repository structure

```
├── notebooks/        00_setup.ipynb … 12_report_pack.ipynb (with saved outputs)
├── results/          tables (CSV) and figures (PNG) from every notebook, plus report_pack.html
├── src/
│   ├── config.py          paths, rating groups and shared settings
│   ├── parse_pgn.py       streaming PGN parser (01)
│   ├── parallel.py        parallel processing over 20,000-game blocks
│   ├── pace_features.py   fast-run detection and matched controls (03)
│   ├── board_features.py  game replay with python-chess (04)
│   ├── timeline.py        per-player game sequences: rematches, sessions, streaks (05)
│   ├── apriori.py         Apriori frequent itemsets and association rules (06)
│   ├── seqmine.py         sequential pattern mining over game sequences (07)
│   ├── time_profiles.py   clock-use profiles by move number and rating (10)
│   └── player_types.py    player features and style clustering for any period (11)
├── data/             raw/ (download from Hugging Face), parsed/ and features/ (rebuilt by the notebooks)
└── requirements.txt
```

## Acknowledgements

The Lichess games are released by Lichess under the Creative Commons CC0 licence. The analysis uses python-chess, pandas, NumPy, SciPy, statsmodels, scikit-learn, matplotlib and PyArrow.

# Outcomes and prediction - methods summary

- Performance = score (1/0.5/0) - Elo expected score; within-player versions subtract each player's mean performance.
- A and B use fixed-effects (within-player) OLS with player-clustered SEs on samples of up to 2,000,000 games.
- C uses a time-based train/test split and HistGradientBoostingClassifier vs logistic regression; permutation importance on 200,000 test losses.
- D aggregates per-move clock data by format x rating group x move number from a sample of games.

## A. Revenge rematches
- After a loss, revenge rematches: within-player performance +0.93 pp (win rate 42.2%, n = 908,687); new opponent: +0.56 pp (n = 2,829,311).
- Mirror (winner's side of rematches): -1.38 pp.
- Fixed-effects regression, revenge_rematch: -0.15 pp (95% CI -0.35 to +0.05).

## B. Cost of unfamiliar openings
- Unfamiliar minus familiar opening (within-player): no streak -0.54 pp, win streak -0.52 pp, loss streak -0.52 pp.
- Fixed-effects regression: unfamiliar -0.47 pp (95% CI -0.70 to -0.23); extra in a loss streak +0.16 pp (95% CI -0.25 to +0.57).

## C. Predicting rematches
- Time-based split: trained on losses before 11 Jun 2018, tested on later losses (test base rate 15.9%).
- 1. in-game (boosted trees): ROC AUC 0.643, average precision 0.242, top-decile rematch rate 28.0% (lift 1.76)
- 2. + context (boosted trees): ROC AUC 0.743, average precision 0.404, top-decile rematch rate 51.5% (lift 3.24)
- 3. + player history (boosted trees): ROC AUC 0.832, average precision 0.505, top-decile rematch rate 57.1% (lift 3.59)
- 3. + player history (logistic regression): ROC AUC 0.800, average precision 0.459, top-decile rematch rate 54.0% (lift 3.40)
- Most important features (permutation, AUC drop): prior_rematch_rate (0.187), lost_on_time (0.084), own_clock_left (0.046), game_was_rematch (0.039), opp_clock_left (0.006).

## D. Time-use profiles
- Sample of up to 2,000 games per 20,000-game block; relative time = seconds / ((base + 40 x increment) / 40).
- Blitz <1200: opening 0.79, middlegame 1.05, endgame 0.47 (relative time per move); peak thinking at move 16
- Blitz 1200-1599: opening 0.59, middlegame 1.00, endgame 0.50 (relative time per move); peak thinking at move 19
- Blitz 1600-1999: opening 0.47, middlegame 1.01, endgame 0.53 (relative time per move); peak thinking at move 21
- Blitz 2000+: opening 0.45, middlegame 1.05, endgame 0.51 (relative time per move); peak thinking at move 20
- Rapid <1200: opening 0.59, middlegame 0.78, endgame 0.40 (relative time per move); peak thinking at move 16
- Rapid 1200-1599: opening 0.48, middlegame 0.76, endgame 0.41 (relative time per move); peak thinking at move 21
- Rapid 1600-1999: opening 0.40, middlegame 0.79, endgame 0.46 (relative time per move); peak thinking at move 21
- Rapid 2000+: opening 0.41, middlegame 0.89, endgame 0.47 (relative time per move); peak thinking at move 19
- Classical <1200: opening 0.37, middlegame 0.49, endgame 0.29 (relative time per move); peak thinking at move 16
- Classical 1200-1599: opening 0.35, middlegame 0.52, endgame 0.31 (relative time per move); peak thinking at move 18
- Classical 1600-1999: opening 0.35, middlegame 0.63, endgame 0.39 (relative time per move); peak thinking at move 21
- Classical 2000+: opening 0.39, middlegame 0.79, endgame 0.46 (relative time per move); peak thinking at move 17

## Limitations
- After a loss the player's rating has dropped and the opponent's has risen; Elo expectations based on pre-game ratings slightly favour the loser in a rematch (see the mirror comparison in A).
- Unfamiliar openings are partly imposed by the opponent (especially as Black), so B mixes choice and circumstance.
- The rematch model predicts association, not intent; Lichess does not record who offered the rematch.
- Time profiles use a ~10% sample of games and whole-second clocks.
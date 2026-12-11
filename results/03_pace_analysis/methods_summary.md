# Pace analysis - methods summary

## Data
- Lichess rated games, 31 May 2018 22:00 to 15 June 2018 23:59 UTC; formats as labelled by Lichess (Blitz, Rapid, Classical).
- Games with at least 20 half-moves and at least 10 timed moves per side; each player's first move excluded (untimed).
- Move time = previous clock - clock after the move + increment (clocks recorded in whole seconds).
- Both players' median move time had to be at least 2 s.

## Definitions
- Typical move time: the player's median move time in that game. Relative move time = move time / typical move time.
- Fast move: a move taking less than 0.5 x the mover's typical move time.
- Event: the opponent completes 3 fast moves in a row (anchored at the 3rd fast move; full run length recorded).
- Reactor windows: the reactor's 3 moves before the run started and 3 moves after the 3rd fast move.
- Event change: mean relative time after - mean relative time before.
- Time-pressure filter: events dropped if the reactor's clock was below 10% of the base time in either window.
- Control: in the same game and for the same reactor, 3 consecutive opponent moves with no fast move, not overlapping the run; the one with the closest before-window pace to the event was chosen (ties: nearest move number).
- Effect: event change - control change (difference-in-differences). Positive = slows down after fast opponent play.
- Game phase by move number of the 3rd fast move: opening <= 10, middlegame 11-30, endgame > 30.
- Rating groups (reactor): <1200, 1200-1599, 1600-1999, 2000+. Provisional: rating change > +/-40 in the game.

## Statistics
- Events averaged per (game, reactor) pair; Wilcoxon signed-rank tests on event change and on the effect; 95% CI = mean +/- 1.96 SE.
- Regression did ~ before_gap per format with game-clustered SEs; intercept = adjusted effect.
- Robustness: without provisional players; opponent low vs not low on time; with vs without increment; run of 3 vs 5+.
- Sensitivity: fast_ratio in {0.33, 0.5} x run_len in {3, 4} on a 10% sample (2,000 games per 20,000-game block).

## Counts in this run
- Events: 1,554,986 in 1,216,033 games; with a matched control: 98.3%.
- Game-reactor pairs analysed: 1,334,107.
- Blitz: 848,903 events, 712,746 games, 753,585 pairs.
- Rapid: 551,077 events, 404,091 games, 458,878 pairs.
- Classical: 155,006 events, 99,196 games, 121,644 pairs.

## Headline numbers (effect = event change - control change, in multiples of the reactor's median move time; positive = slows down)
- Blitz: -0.754 (95% CI -0.758 to -0.750), n = 753,585 game-reactor pairs
- Rapid: -0.860 (95% CI -0.866 to -0.854), n = 458,878 game-reactor pairs
- Classical: -0.964 (95% CI -0.980 to -0.948), n = 121,644 game-reactor pairs
- Blitz, regression-adjusted: -0.875 (95% CI -0.889 to -0.861)
- Rapid, regression-adjusted: -0.947 (95% CI -0.953 to -0.941)
- Classical, regression-adjusted: -1.019 (95% CI -1.035 to -1.003)

## Quiet-move check (no captures, checks or promotions in the run, the reactor's windows or the control)
- Blitz: -0.921 (95% CI -0.968 to -0.874), n = 4,917 pairs (0.6% of all events overall)
- Rapid: -0.905 (95% CI -0.983 to -0.828), n = 2,734 pairs (0.6% of all events overall)
- Classical: -0.927 (95% CI -1.227 to -0.627), n = 594 pairs (0.6% of all events overall)

## Limitations
- Clocks are whole seconds, so very fast blitz moves (0-1 s) can't be separated.
- Phases are by move number, not by material on the board.
- Controls come from the same game a few moves away; not a perfect counterfactual.
- Only 15 days of data (June 2018).
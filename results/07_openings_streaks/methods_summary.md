# Openings and streaks (RQ3) - methods summary

## Data and definitions
- 8,482,347 eligible player-games (player already had >= 10 earlier games with the same colour) from 127,564 players.
- Opening = opening family (Lichess name before ':'); history tracked separately for White and Black.
- Unfamiliar opening: family never played before with that colour. Robustness: family < 5% of earlier games with that colour.
- Win (loss) streak: the previous 2 or more games were all wins (losses); otherwise no streak. Session version: counting only games in the current session (gaps <= 30 min).

## Methods
- Unfamiliar-opening rate by streak state with binomial 95% CIs; chi-square tests vs no streak; split by format, rating group and colour.
- Dose-response by streak length (1-5+).
- Logistic regression on a random sample of up to 500,000 games, controls: log history, format, colour, rating group, late in session; player-clustered SEs.
- Within-player linear probability model (player fixed effects by demeaning), player-clustered SEs.
- Contiguous sequential pattern mining over each player's game sequence (tokens = result + opening type); rules previous 1-4 games -> unfamiliar next, min 200 occurrences.

## Headline numbers
- Unfamiliar-opening rate: no streak 22.08%, after a win streak 21.78%, after a loss streak 22.81%.
- Logit odds ratios vs no streak: win streak 0.992, loss streak 1.054 (see table for CIs).
- Within-player effect: win streak -0.18 pp, loss streak +0.69 pp.

## Limitations
- The opening family depends on both players; the Black side partly reflects the opponent's choice.
- 15 days of data: 'never played before' means never in this window, not never in the player's career.
- Opening families are broad; a new variation within a familiar family counts as familiar.
# Tilt and session effects - methods summary

- 11,715,854 player-games of 194,958 players with >= 5 games; 8,118,277 games preceded by a game in the same session (gap <= 30 min).
- Performance = score (1/0.5/0) - Elo expected score; within-player version subtracts each player's mean performance.
- Compared next-game performance after wins, draws, losses and different kinds of loss; by losing-streak length and by waiting time after a loss.
- Session effects: performance by position in session; probability that a game ends the session, by result and losing streak.
- Fixed-effects regression (within-player demeaning, player-clustered SEs) on up to 2,000,000 games.

## Headline numbers (within-player, percentage points of score)
- After a win -0.24, after a draw +0.01, after a loss +0.58.
- Regression: previous loss +0.34 pp (95% CI +0.17 to +0.52); rematch after a loss +0.39 pp; each extra game in the session +0.001 pp.

## Limitations
- Elo expected score approximates Lichess's Glicko-2; rating changes within the 15 days are not modelled.
- Within-player effects remove stable skill differences but not day-to-day form.
- Who chooses to keep playing after a loss is self-selected; the effects are associations, not causal estimates.
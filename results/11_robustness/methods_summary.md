# Robustness checks - methods summary

## Robustness verdict
- RQ1 event lifts, all losses (window 2-15 min): Spearman vs 5 min: 1.00-1.00; 0 side switches among 19 clear events x 4 windows -> holds: yes
- RQ1 event lifts, fresh pairings (window 2-15 min): Spearman vs 5 min: 1.00-1.00; 0 side switches among 9 clear events x 4 windows -> holds: yes
- RQ1 headline Apriori rules (lift > 1): 2 min 100%, 3 min 100%, 5 min 100%, 10 min 100%, 15 min 100% -> holds: yes
- Tilt gap (after loss − after win), session gap 15-60 min: +0.96 to +0.99 pp; significant at 5/5 gaps -> holds: yes (same sign at every gap)
- Quitting gap (loss − win), session gap 15-60 min: +5.53 to +5.83 pp; significant at 5/5 gaps -> holds: yes (same sign at every gap)
- Revenge gap (rematch − new opponent), session gap 15-60 min: +0.32 to +0.41 pp; significant at 5/5 gaps -> holds: yes (same sign at every gap)
- RQ2 pace effect, Blitz (10 definitions): -0.959 to -0.671; CI excludes 0 in 10 -> holds: yes (same sign as main in 10/10)
- RQ2 pace effect, Rapid (10 definitions): -1.214 to -0.821; CI excludes 0 in 10 -> holds: yes (same sign as main in 10/10)
- RQ2 pace effect, Classical (10 definitions): -1.369 to -0.895; CI excludes 0 in 10 -> holds: yes (same sign as main in 10/10)
- RQ3 loss-streak effect (9 definitions): +0.04 to +0.52 pp; p < 0.05 in 6/9 -> holds: mostly (main estimate not significant (null result))
- RQ3 win-streak effect (9 definitions): -0.69 to -0.10 pp; p < 0.05 in 5/9 -> holds: yes (main estimate significant)
- 11 B cost of unfamiliar opening (9 definitions): -1.03 to -0.26 pp; p < 0.05 in 6/9 -> holds: yes (main estimate significant)
- Behaviours are stable traits (week 1 vs week 2): RQ1 0.74, RQ3 0.60, RQ2 0.07 -> holds: - (strongest: pace index (clock use) (0.83); weakest: score vs expected (-0.19))
- Style types reproducible (blitz specialists): k = 3, silhouette 0.09, split-half ARI 0.86 -> holds: -
- Style types reproducible (slower format players): k = 3, silhouette 0.08, split-half ARI 0.71 -> holds: -

## Methods
- Rematch window: immediate rematch redefined with limits [2, 3, 5, 10, 15] minutes (main 5); single-event lifts for all losses and for fresh pairings (in-game events only); Spearman rank correlation of lifts with the main window; events with |lift - 1| >= 0.03 and >= 200 losses checked for switching sides; the top 10 rules from 06 re-evaluated at each window.
- Session gap: sessions redefined with gaps [15, 20, 30, 45, 60] minutes (main 30); within-player next-game performance after a loss vs a win, P(session ends) after a loss vs a win, rematch vs new opponent after a loss.
- Fast-move definition: pace events re-extracted on a fixed 10% sample (2,000 games per 20,000-game block) with fast ratio 0.4 and 0.6, window 2 and 4, time-pressure filter 5% and 20%; combined with 03's sensitivity runs (fast ratio 0.33/0.5 x run 3/4).
- Unfamiliar opening: within-player linear probability model (RQ3) and within-player performance regression (11 B) re-estimated for 9 definitions (history >= 5/10/20/30 games, outcome games from 4/8/11 June, streak 2+ or 3+), up to 500,000 games each, player-clustered SEs.
- Out-of-sample types: features and style clusters (08 section 6b method) from games before 08 June 2018; behaviours re-measured on later games; players with >= 30 week-1 and >= 20 week-2 games.

## Limitations
- Section 3 uses a 10% sample, so its intervals are wider than the main result in 03.
- Later start dates (section 4) also mean fewer games and a shift towards more active players.
- Week-1 / week-2 measures are noisy for players with few games; correlations are attenuated by that noise, so they are lower bounds on true stability.
# Player style clustering - methods summary

- 104,170 players with at least 30 games in the data.
- 23 features per player (activity, results, clock use, style, openings, RQ1-RQ3 behaviours); see the table in the notebook.
- Preprocessing: log10(games); missing values -> median; clipped at the 1st/99th percentile; standardised to z-scores.
- K-means (10 initialisations) for k = 2..8; k chosen by the silhouette score (computed on up to 20,000 players): k = 2.
- Stability: adjusted Rand index between models fitted on two random halves = 0.988.
- PCA for visualisation: PC1 and PC2 explain 16.2% and 13.7% of the variance.

## Clusters
- Cluster 0 (67,917 players, 65.2%): high share_blitz (+0.7), low share_rapid (-0.6), high timeout_win_rate (+0.4), high pace_index (+0.3)
- Cluster 1 (36,253 players, 34.8%): low share_blitz (-1.3), high share_rapid (+1.1), low timeout_win_rate (-0.7), low pace_index (-0.6)

## Style-only clustering: blitz specialists (64,513 players; format, activity and rating excluded from features)
- k = 3 (chosen from 3-6 by silhouette = 0.085); stability ARI = 0.927.
- Type 0 (25,916 players, mean rating 1531): low timeout_loss_rate (-0.6), high resign_loss_share (+0.5), low time_trouble_share (-0.5), high stop_after_loss (+0.4)
- Type 1 (20,175 players, mean rating 1761): high avg_moves (+0.8), low stop_after_loss (-0.8), high games_per_session (+0.8), high rematch_after_loss (+0.7)
- Type 2 (18,422 players, mean rating 1354): high pace_index (+1.0), high timeout_loss_rate (+0.9), low resign_loss_share (-0.8), high lost_winning_rate (+0.7)

## Style-only clustering: slower format players (29,532 players; format, activity and rating excluded from features)
- k = 3 (chosen from 3-6 by silhouette = 0.080); stability ARI = 0.794.
- Type 0 (13,754 players, mean rating 1420): high stop_after_loss (+0.5), low time_trouble_share (-0.4), low games_per_session (-0.4), low rematch_after_loss (-0.4)
- Type 1 (8,950 players, mean rating 1621): low stop_after_loss (-0.9), high games_per_session (+0.8), high rematch_after_loss (+0.7), high avg_moves (+0.6)
- Type 2 (6,828 players, mean rating 1408): high timeout_loss_rate (+1.1), high time_trouble_share (+1.0), high pace_index (+1.0), low resign_loss_share (-0.8)

## Limitations
- K-means assumes roughly spherical clusters of similar spread; styles may be more continuous than discrete.
- Features are computed over only 15 days; casual players' rates are noisy, hence the minimum-games filter.
- Imputed features (pace reaction, tilt) pull players with little data towards the middle.
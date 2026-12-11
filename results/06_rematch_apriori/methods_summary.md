# Rematch analysis (RQ1) - methods summary

## Data
- 5,675,057 losses (decisive games from the loser's side); losses in the last 30 minutes of the data were excluded.
- Immediate rematch: the loser's next game was against the same opponent and started at most 5 minutes after the loss ended (any format). Overall rate: 16.01% of losses.

## Method
- Each loss is a transaction of 23 binary event items plus REMATCH (see the item table in the notebook).
- Apriori (own implementation, bitset counting) with min support 0.002 and itemsets of up to 4 items; rules {events} -> REMATCH with support >= 0.001.
- Measures: support = P(events and rematch); confidence = P(rematch | events); lift = confidence / P(rematch); leverage = P(events and rematch) - P(events)P(rematch).
- Redundant rules (a subset rule already has at least the same lift) were removed.
- Second analysis restricted to fresh pairings (the lost game was not itself a rematch) with in-game items only (end type, blunders, material, clocks, rating gap, length).
- Repeated within each rating group (<1200, 1200-1599, 1600-1999, 2000+) and each format; robustness without provisional players and among losers who kept playing within 5 minutes.

## Headline rules (all losses)
- checkmated & late_in_session & this_game_was_a_rematch -> REMATCH: support 0.0123, confidence 0.532, lift 3.32
- late_in_session & lost_to_higher_rated & this_game_was_a_rematch -> REMATCH: support 0.0075, confidence 0.523, lift 3.27
- checkmated & short_game & this_game_was_a_rematch -> REMATCH: support 0.0036, confidence 0.519, lift 3.24

## Fresh pairings, in-game events only (base rematch rate 11.02%)
- checkmated & short_game -> REMATCH: support 0.0071, confidence 0.151, lift 1.37
- checkmated & lost_to_lower_rated -> REMATCH: support 0.0026, confidence 0.142, lift 1.29
- early_queen_blunder -> REMATCH: support 0.0021, confidence 0.131, lift 1.19
- lost_as_black & queen_blunder & resigned -> REMATCH: support 0.0090, confidence 0.130, lift 1.18
- queen_blunder & reached_endgame & resigned -> REMATCH: support 0.0080, confidence 0.130, lift 1.18
- lowest: lost_on_time -> REMATCH: confidence 0.074, lift 0.67
- lowest: lost_on_time_while_ahead -> REMATCH: confidence 0.093, lift 0.84
- lowest: short_game -> REMATCH: confidence 0.103, lift 0.93

## Lowest-lift rules
- fmt_Classical -> REMATCH: support 0.0048, confidence 0.090, lift 0.56
- first_game_of_session -> REMATCH: support 0.0337, confidence 0.106, lift 0.66
- lost_on_time -> REMATCH: support 0.0264, confidence 0.116, lift 0.72

## Limitations
- Association, not causation: an item with high lift co-occurs with rematches but may not cause them.
- End time is estimated from the clocks, so the 5-minute window is approximate.
- Lichess does not record who offered the rematch; a rematch may be the winner's idea.
- 'Resigned' also includes rare abandoned games; 'Time forfeit' includes players who left the game, who cannot rematch.
- Momentum items (game already a rematch, late in session) dominate the all-losses rules; the fresh-pairing analysis isolates in-game effects.
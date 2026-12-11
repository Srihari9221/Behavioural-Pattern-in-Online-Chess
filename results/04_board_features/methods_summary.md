# Board features - methods summary

- Every game was replayed move by move with python-chess (version 2.0.0).
- Material values: pawn 1, knight 3, bishop 3, rook 5, queen 9; material_diff = White - Black after each half-move, updated from captures and promotions.
- Queen loss: the first half-move at which a side has no queen; it counts as a real loss (not a trade) if that side is still >= 5 points behind two half-moves later.
- Endgame: first move at which non-pawn material (both sides, kings excluded) is <= 26 points (62 at the start).
- End type from the final position and the PGN termination: checkmate, resignation (decisive without mate or time forfeit), timeout, timeout_draw, stalemate, insufficient material, threefold repetition, fifty-move rule, draw agreed (other draws).
- Time use from the clocks: median seconds per move (first move excluded), share of moves with < 10% of base time left, clock left at the end.

## Counts
- Blitz: 4,202,219 games replayed, 100.00% fully legal, checkmate agreement with PGN '#' 100.00%.
- Rapid: 1,411,240 games replayed, 100.00% fully legal, checkmate agreement with PGN '#' 100.00%.
- Classical: 315,336 games replayed, 100.00% fully legal, checkmate agreement with PGN '#' 100.00%.
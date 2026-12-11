# Player timelines - methods summary

- Each game was turned into two player-game rows (White's and Black's view); all three formats were merged and sorted by player and start time.
- Game end time = start time + sum of both players' move times from the clocks (a slight underestimate).
- Immediate rematch: the player's next game is against the same opponent and starts at most 5 minutes after the game ends (any format).
- Session: consecutive games with no gap longer than 30 minutes.
- Streak before a game: run of identical results (W/L/D) immediately before it, over all games and within the session.
- Opening history: number of earlier games with the same opening family and colour, and with the same colour overall.
- Expected score from Elo: 1 / (1 + 10^((opp - own) / 400)).

## Counts
- 11,857,590 player-game rows, 5,928,795 games, 262,977 players, 3,699,513 sessions.
- Immediate rematch after 16.01% of losses, 16.02% of wins, 19.60% of draws.
- Median games per session: 2; single-game sessions: 40.7%.
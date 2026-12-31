# Spec

**User:** someone on a game team who decides how far apart in rating two opponents may be.

## Criteria

1. Reads a match log with two ratings and a result, and turns Lichess files into such a log without player names.
2. Fits the expected points for each rating gap, and is closer to the real results than the standard Elo formula on matches it has not seen.
3. Says from which gap a match is one-sided, with a range, and how many matches in the log were.
4. For each allowed gap, shows the share of one-sided matches, the average wait and the players left unmatched, from a simulated queue that is labelled so.
5. Refuses logs that are too small or whose ratings do not predict who wins.
6. `demo` works offline and writes one page with nothing loaded from elsewhere.

## Out of scope

- Pairing live players. It studies a log and does not run in a game server.
- Team games, and other causes of unfair matches such as lag or cheating.
- Computing the ratings themselves.

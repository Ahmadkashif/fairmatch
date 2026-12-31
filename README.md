# fairmatch

Games try to pair equal players, but a strict search makes people wait, so they widen it and the matches get lopsided. fairmatch reads your match log and shows how one-sided matches get at each allowed rating gap, using real results instead of the textbook formula.

![The demo page: a seesaw tipping toward the favourite at a gap of 300 points, with a table for other gaps](demo/screenshot.png)

It gives advice from a log. It does not pair live players.

## Quick start

```sh
uv run fairmatch demo
uv run fairmatch report matches.csv --page report.html
```

`matches.csv` needs `rating_a`, `rating_b` and `result`: 1 if A won, 0 if B won, 0.5 for a draw. With `time` (seconds, or a date and time) it also simulates a queue. With `pool` it keeps separate queues apart, such as ranked and casual.

| Option | What it does |
|---|---|
| `--one-sided 0.8` | Counts a match as one-sided when the favourite is expected to take 80% of the points. The default is 75%. |
| `--widths 50,100,any` | Allowed gaps to try |
| `--grow 2` | Lets the allowed gap grow by 2 points for each second of waiting |
| `--patience 120` | Seconds before a player gives up. The default is 300. |
| `--pool blitz` | Uses one pool only |

For chess games from [Lichess](https://database.lichess.org/): `zstd -dc games.pgn.zst | uv run fairmatch convert - > matches.csv`.

## How it works

1. It fits two numbers to the log: how much a rating point is worth, and the head start of side A (White, in chess). This is a small logistic fit.
2. It finds the gap at which the favourite takes 75% of the points.
3. It replays the log as a queue. Players arrive about when they really did, and each gets the closest opponent within the allowed gap.

It needs only Python.

## Results

Fitted on 121,114 rated Lichess games from January 2013 and scored once on February 2013, 123,696 games.

| Rating gap | Games | Favourite's real points | fairmatch | Elo formula |
|---|---|---|---|---|
| 0 to 50 | 27,804 | 53.0% | 52.8% | 53.5% |
| 100 to 150 | 20,280 | 64.0% | 63.6% | 67.0% |
| 200 to 300 | 18,865 | 74.7% | 75.1% | 80.1% |
| 300 to 400 | 9,051 | 81.9% | 82.6% | 87.8% |
| 400 to 600 | 6,104 | 89.0% | 89.4% | 93.6% |

| Method | Average miss, in points | Log loss |
|---|---|---|
| **fairmatch** | **0.25** | **0.6145** |
| Look-up table of January's results, by 25-point steps | 0.31 | 0.6150 |
| Elo formula | 3.08 | 0.6198 |

- Elo is too sure of the favourite. It calls a match one-sided from a gap of 191 points. The real results say 243.
- The gain over Elo holds up when the days are redrawn (95% interval of the log loss difference: 0.0046 to 0.0058). The gain over the look-up table is tiny.
- You don't need a huge log. In tests on January, 1,000 games were enough to beat Elo in 10 of 10 tries.
- I had already seen that Elo was too sure on January's games before starting. February was new.

**Simulated queue**, February 2013, players leaving after 5 minutes:

| Allowed gap | One-sided matches | Average wait | Left unmatched |
|---|---|---|---|
| 50 | 0% | 1:28 | 15.2% |
| 100 | 0% | 0:58 | 7.2% |
| 200 | 0% | 0:35 | 2.7% |
| 300 | 12% | 0:25 | 1.2% |
| 400 | 26% | 0:20 | 0.6% |
| any | 37% | 0:14 | 0.1% |

In the real games, 21% were one-sided. Gaps under 243 always show 0% because of how one-sided is defined.

## Limits

- **The waits are simulated.** Lichess publishes no waiting times. Your real queue will differ, so compare the rows with each other rather than trusting the seconds.
- The log holds only players who got a match. People who gave up are missing, so real queues are busier than the simulated one.
- Each arrival is moved at random by up to 10 minutes. Without that, the two players of a real match would turn up together and find each other at once. Moving them by up to 30 minutes gave nearly the same table.
- People chose some of these games themselves. Those who accept a much stronger opponent may differ from those a queue would pair.
- The numbers above are for chess on one site in 2013. Fit your own log.
- The range around the limit treats matches as independent. The same people play many of them, so the true range is somewhat wider.

## Data and licence

The repo holds three days of games as ratings, times and results, without player names. See [DATA_LICENSES.md](DATA_LICENSES.md). The code is MIT.

To repeat the test, put the January and February 2013 files in `data/` as `lichess_2013-01.pgn.zst` and `lichess_2013-02.pgn.zst`, then run `python3 scripts/study.py test` and `python3 scripts/queue_study.py`.

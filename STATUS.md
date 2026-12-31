# Status

**State:** done.

**Tests:** `uv run pytest` from a clean copy: `19 passed in 0.84s`

**Demo:** `uv run fairmatch demo`, offline, about a second, writes `demo/index.html`.

| Criterion | Evidence |
|---|---|
| 1. Reads logs, drops names | `test_report_command`, `test_times_in_iso_form`, `test_convert_drops_names_and_unfinished_games` |
| 2. Closer than Elo on unseen matches | `study/test.json`: average miss 0.25 points against 3.08. `test_fit_finds_a_known_curve` |
| 3. One-sided gap with a range | `test_plain_curve_is_the_elo_formula`, `test_report_command` |
| 4. Simulated queue | `test_queue_by_hand`, `test_closest_waiting_player_is_taken`, `test_a_growing_gap_pairs_later`, `test_every_player_is_counted_once_and_no_gap_is_too_wide`, `test_pools_are_not_mixed` |
| 5. Refuses weak logs | `test_ratings_that_mean_nothing_are_refused`, `test_one_sided_logs_do_not_break_the_fit` |
| 6. Offline page | `test_demo_page_is_self_contained`, page viewed at 1100 and 375 pixels wide |

**Known gaps**

- Waiting times are simulated. No public log with real ones was used.
- Tested on chess only.
- Two-player matches only, no teams.

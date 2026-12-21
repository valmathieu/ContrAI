# Changelog

All notable changes to the ContrAI workspace are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).
All six workspace packages (`contrai-core`, `contrai-data`, `contrai-engine`, `contrai-analyzer`,
`contrai-scraper`, `contrai-stats`) are versioned in lockstep — a single version covers the whole workspace.

## [Unreleased]

### Added

- (scraper) `SIGUSR1` drains a fleet: no new game, the games in hand finish within the overrun, then `fleet_drained` and an idle hold. See [scraper docs](docs/scraper/index.md).
- (scraper) A down fleet worker gets a probation login after `revive_after_minutes`, doubling to `revive_max_minutes`; `revive_attempts` failures retire it. See [scraper docs](docs/scraper/index.md).
- (scraper) `[fleet].seekers` (default 0) keeps workers on the online menu that all hunt each lobby start at once; the watcher stays, the first table claim wins. See [scraper docs](docs/scraper/index.md).
- `deploy/drain.sh` drains the box's fleet, waits for `fleet_drained`, then stops the service, so a planned stop loses no game. See `deploy/install.md` §5.
- (core) `RuleConfig.bids_above_ladder_top` (off by default, on in `tournament`) lets numeric bids run to 240 under any trump, as the observed tables do. See [core docs](docs/core/index.md).
- (stats) New `contrai-stats` package: `contrai-stats duo A B` draws a duo's profile and performance plates against the corpus, in English or French. See [stats docs](docs/stats/index.md).

### Fixed

- (scraper) The walk closes the site's post-release notes before the online action, via the optional `release_notes_close` key; 63 fleet logins failed behind them. See [scraper docs](docs/scraper/index.md).
- (scraper) A fleet worker whose lobby sends only keepalives for 15 min (`HALL_QUIET_S`) now logs `hall_deaf` and rebuilds; such workers sat deaf for 4–15 h. See [scraper docs](docs/scraper/index.md).
- (scraper) The fleet's `standing_by` journal line names the page's place as `place`; it used to overwrite the line's `at` timestamp with `menu` or `table`.
- (engine) `contrai verify` accepts the team's 250 card points on a failed Solo Slam the team swept; all six such corpus rounds were wrongly `suspect`. See [engine docs](docs/engine/index.md).
- (engine) Verdicts name their verifier; `contrai verify --stale` and `contrai catalog` treat one from other code as stale, so a verifier fix no longer leaves overturned verdicts. See [engine docs](docs/engine/index.md).
- (engine) `contrai verify --stale` reports skipped records as "their verdict is current", not "newer", since a newer verdict from other code is re-checked.
- (engine) `contrai verify` refuses a sweep's flat card points when the replay split the pile; it only checked the sweeper's side.
- (scraper) Each scraping session's state requests carry ids of their own; the site dropped ids a sibling had just sent, leaving 47% of first score reads unanswered with 16 workers. See [scraper docs](docs/scraper/index.md).
- (scraper) A stray play from the table a worker had just left no longer names the seated table's record; 5 of 19 such corpus games were misfiled. See [scraper docs](docs/scraper/index.md).
- (scraper) The recorder writes a game whose buffer holds a stray play of the previous table, logging `stragglers_dropped`; 19 such games were refused as `several_games`.
- (scraper) A player level the site sends as a number (since 2026-10-15) is recorded as text; such records were unreadable, 1057 games in the 2026-10-18 harvest.

## [0.6.0] - 2026-09-28

Fleet and corpus release: the scraper stops hopping tables blind. `contrai-scrape fleet` runs up to 25 accounts that wait in the lobby and chase each tournament game from its first card; on the box, a 20-hour run matched 97% of starts and recorded 142 rounds/h against `run`'s ~33. Observed tables now score as they really do (held disputes and their carried pot, the sweep substitutes) in a `contrai-record/2` format. Scraped games gather into one corpus: `contrai-scrape corpus build` rebuilds one record per game from every machine's raw logs, `contrai verify --stale` and `contrai catalog` judge and index it, and `corpus backup` / `corpus check` save it. `contrai replay` gains a trick grid and the AI's reasons.

### Added

- (engine) `contrai replay` trick grid: `g N` on the picker, or `g` at any stop, shows the round's tricks 4 × 2 with leader, winner, points, belote and auction. See [Replaying a game](docs/engine/replay.md).
- (engine) `contrai replay` gains `a`: skip the rest of the auction and stop on the contract, one key before the first card. See [Replaying a game](docs/engine/replay.md).
- (engine) `contrai replay` shows why each recorded AI seat acted, compact with `w` for more, and flags what it would now play instead. See [Replaying a game](docs/engine/replay.md).
- (engine) `Rationale.drawn_from`: the expert AI names the level cards a discard was drawn from at random; the debug panel shows it. See [AI ladder docs](docs/ai-ladder/rule_based.md).
- (data) `read_verdict(path)` and `GameVerdict.from_json` read a verdict file back, refusing anything `write_verdict` would not write. See [data docs](docs/data/index.md).
- (data) `build_catalog(root)` rebuilds `<root>/catalog.sqlite`, a SQLite index of games, seats, rounds and verdicts with player and clean-round views. See [data docs](docs/data/index.md).
- (engine) `contrai catalog [ROOT] [--player ID_OR_NAME]` rebuilds the corpus index with a summary, or lists one player's games. See [engine docs](docs/engine/index.md).
- (engine) `contrai verify --stale` skips records whose verdict is newer, so after a corpus build only the changed games are replayed. See [engine docs](docs/engine/index.md).
- (engine) `contrai verify` rebuilds a finished game's missing final totals from the replay when no pot can be pending; `--player` lines mark them `(replayed)`. See [engine docs](docs/engine/index.md).
- (data) `GameVerdict.replayed_totals` and catalog `games.totals_basis`: a finished game with no stated final totals takes the replay's, `winner_basis = 'replayed'`; catalog schema 2. See [data docs](docs/data/index.md).
- (core) `RuleConfig.substitute_survives_doubling` and `personal_sweep_marks_solo_slam` (§9.6) — the observed tables' sweep scoring, both set in the `tournament` preset. See [core docs](docs/core/index.md).
- (core) `RuleConfig.defense_sweep_marks_substitute` (§9.6): a defense taking all 8 tricks marks 250 made, not 160; on in `tournament`. See [engine docs](docs/engine/index.md).
- (core) `RuleConfig.dispute_resolution` (§9.6): `failed` / `shared` / `held` settles an exact tie, doubled or not; the `tournament` preset holds it. See [core docs](docs/core/index.md).
- (engine) A held tie's points go to whoever wins the next contract (`Game.dispute_pot`, `RoundScore.carried_over`); the recap shows the pot. See [engine docs](docs/engine/index.md).
- (engine) `contrai verify` checks the dispute points a round pays out; a record that cannot say reads `partial`. See [engine docs](docs/engine/index.md).
- (scraper) A held dispute round is recorded as `held`, and each round's `carried_over` is inferred from the running totals, or `null`. See [scraper docs](docs/scraper/index.md).
- (scraper) `load_accounts` — `accounts.toml` beside the profile lists labelled spectator accounts for a fleet; values may read `env:NAME`, labels never carry the address. See [scraper docs](docs/scraper/index.md).
- (scraper) `SharedEgressGate` — overlapping egress checks share one probe and a passing reading answers for `max_age_s`; a refusal is never reused. See [scraper docs](docs/scraper/index.md).
- (scraper) `HealthLog.worker(label)` — a fleet worker's lines carry `worker` and its own counters; `fleet_heartbeat` adds the workers up. `run`'s lines are unchanged. See [scraper docs](docs/scraper/index.md).
- (scraper) `Spectator` walks the lobby, choosing each back control by the screen it sits on, and `check-profile` walks it too; its seven `[selectors]` keys are optional. See [scraper docs](docs/scraper/index.md).
- (scraper) `LobbyWatcher` — announces each tournament game's four accounts off the lobby's socket as it starts; its `lobby_table` event and `lobby_*` paths are optional. See [scraper docs](docs/scraper/index.md).
- (scraper) `TableRegistry` — a fleet claims a chase by roster and a table by id; a table another worker holds is refused first, as `claimed_by_other`. See [scraper docs](docs/scraper/index.md).
- (scraper) `Recorder(target=ChaseTarget)` chases a lobby roster: all four accounts or refused, a scan budgeted on distinct tables and a deadline, give-ups logged with a reason. See [scraper docs](docs/scraper/index.md).
- (scraper) `contrai-scrape fleet` — up to 25 workers wait in the lobby and chase every tournament game from its first card, with per-worker budgets and an optional `[fleet]` profile section. See [scraper docs](docs/scraper/index.md).
- (scraper) Fleet startup census — each worker sweeps `census_hops` tables once, recording nothing; a `census` line estimates the tournament population from resightings. See [scraper docs](docs/scraper/index.md).
- (scraper) `carried_over` is inferred across rounds whose running totals were never read, when the totals around them leave no room for a pot. See [scraper docs](docs/scraper/index.md).
- (scraper) A fleet keeps at most two workers in the lobby and one logged-in spare; other idle workers log out until needed (`[fleet].lobby_watchers`, `spares`). See [scraper docs](docs/scraper/index.md).
- (scraper) A fleet window records the tournament games already running when it opens, one worker per table, from the mid-game join (`[fleet].bootstrap_enabled`). See [scraper docs](docs/scraper/index.md).
- (data) `choose_copy` keeps one record per game among several copies (scored rounds, rounds, final totals, earliest join) and says why each other lost. See [data docs](docs/data/index.md).
- (data) `import_raw` and `raw_logs` keep a corpus's raw logs append-only; `write_games` rewrites only the games that changed, so the others keep their verdicts. See [data docs](docs/data/index.md#the-corpus).
- (scraper) `contrai-scrape corpus build` gathers raw logs from every machine and rebuilds one record per game, safely re-runnable, with a `build.json` report. See [scraper docs](docs/scraper/index.md#the-corpus).
- (scraper) `corpus build` reuses each unchanged raw log's parse from `ROOT/cache/`, so adding logs parses only the new or grown ones; `--full` re-parses all. See [scraper docs](docs/scraper/index.md#the-parse-cache).
- (scraper) `contrai-scrape corpus backup ROOT --to DIR` zips raw logs, games and report with a SHA-256 manifest; `corpus check` re-verifies an archive. See [scraper docs](docs/scraper/index.md#the-corpus).
- (scraper) `deploy/compose.fleet.yml` runs the box's container as a fleet, with a read-only `accounts.toml` and the VPN confinement unchanged. See [install guide](deploy/install.md).

### Changed

- (data) The verdict model — `Verdict`, `GameVerdict`, `write_verdict` and the rest — moves to `contrai_data`; `contrai_engine.replay` still re-exports it. See [data docs](docs/data/index.md).
- (data) **BREAKING:** Records are `contrai-record/2`: a `held` outcome and a nullable `carried_over`, which the engine now writes for real. `/1` still loads; older builds refuse `/2`. See [data docs](docs/data/index.md).
- (engine) **BREAKING:** `sweep_substitute(tag)` takes the ruleset, and a doubled sweep is now tagged `UnannouncedSlam`. Call `sweep_substitute(tag, rules)`; re-parse older scraped records.
- (scraper) `open_spectator` is now built on `open_browser` plus `open_session`, so one Chromium can carry several isolated sessions; its behaviour is unchanged. See [scraper docs](docs/scraper/index.md).
- (scraper) `profile.example.toml`'s chase budget rises to 20 tables / 60 s: 30 s missed a third of the starts at a ~14-table peak.

### Fixed

- (scraper) `contrai-scrape parse` leaves a game already recorded under the output root untouched and reports it, instead of appending a second copy. See [scraper docs](docs/scraper/index.md).
- (scraper) A re-parsed record's `created_at` is when its game was last heard from (server clock, else the log's start), not the re-parse time; re-parses are byte-identical. See [scraper docs](docs/scraper/index.md).
- (scraper) `contrai-scrape parse` no longer needs the account's `env:` variables set: `load_profile(path, resolve_secrets=False)` leaves them unread. See [scraper docs](docs/scraper/index.md).
- (scraper) `check-profile` compares options only on a tournament table (others read `not compared`), and its `login` line no longer prints the account address. See [scraper docs](docs/scraper/index.md).
- (scraper) A fleet worker's first failed session retries after 30 s, not a 5-minute poll, so its lobby place is not left empty. See [scraper docs](docs/scraper/index.md).
- (scraper) A chase whose hop cannot be clicked (a table still loading) gives up as `hop_failed` instead of ending the worker's session. See [scraper docs](docs/scraper/index.md).
- (scraper) A record whose session missed its first round's deal (a late chase, even after passed-out rounds) now carries `observed_from` instead of claiming the game seen whole. See [scraper docs](docs/scraper/index.md).
- (scraper) A game seated again after it was recorded is refused (`already_recorded`) instead of appended as a second record to the same file. See [scraper docs](docs/scraper/index.md).
- (engine) `contrai replay` frames fit a 40-row terminal (they were 42–54 rows): one-line keys, a shorter log, a repaint instead of more output. See [Replaying a game](docs/engine/replay.md).
- (engine) `contrai verify` no longer calls a late-joined record suspect for paying a pot from a tie it never saw; that carry reads `unchecked`. See [engine docs](docs/engine/index.md).
- (engine) `contrai verify` accepts an announced Solo Slam's 500 in a swept round's card-points column, not 250 only. See [engine docs](docs/engine/index.md).
- (engine) `contrai verify` accepts a defense sweep's card points stated as 250, as the observed tables write them. See [engine docs](docs/engine/index.md).
- (engine) A doubled sweep is tagged an unannounced slam and always made, so a swept doubled 170 no longer scores as a failure. See [engine docs](docs/engine/index.md).
- (scraper) A doubled sweep is recorded as an unannounced slam — the multiplier no longer suppresses the classification.
- (scraper) Observed rounds record `last_trick`, the rebuilt eighth trick's winner confirmed by the site's card points, so `contrai verify` checks it. See [scraper docs](docs/scraper/index.md).
- (scraper) The live recorder refuses a buffer holding two games or two tables, logged as `record_refused`, instead of merging them into one record. See [scraper docs](docs/scraper/index.md).
- (scraper) The pre-game draw at round 0 is left out by name (`[wire].draw_verb`) instead of reported as a round joined mid-play. See [scraper docs](docs/scraper/index.md).
- (scraper) `Spectator.log_in` dismisses a first-visit tutorial drawn after its first look and retries the login entry once, instead of failing the session.
- (scraper) A game still being watched when the time limit passes is written `observer_left`, instead of `abandoned` followed by a hop. See [scraper docs](docs/scraper/index.md).
- (scraper) `return_to_lobby` leaves a table through the optional `[selectors].table_exit`: 3.6 s back to the lobby, no new login, where every return rebuilt the session. See [scraper docs](docs/scraper/index.md).
- (scraper) Score rows no longer shift onto the wrong round after a passed-out round, which has no row on the site's score sheet. See [scraper docs](docs/scraper/index.md).
- (scraper) Passed-out rounds are recorded — deal, four passes, an `all_pass` score line — instead of skipped as "dealer unknown". See [scraper docs](docs/scraper/index.md).
- (scraper) A game whose game-over flag was seen is written `target_reached`, even if the spectator is then sent away; with no final snapshot its totals are null. See [scraper docs](docs/scraper/index.md).
- (scraper) A score read counts only when its snapshot arrives; an unanswered state request is logged `state_unanswered` and retried once on the other socket. See [scraper docs](docs/scraper/index.md).
- (scraper) A fleet worker whose lobby sends nothing for 60 s logs `hall_deaf` and rebuilds its session, the first time without spending budget. See [scraper docs](docs/scraper/index.md).
- (scraper) A panel click no longer fails when the rail toggle hides between the look and the click. See [scraper docs](docs/scraper/index.md).
- (scraper) A game seated too late to see a round writes no record; `record_skipped` logs it instead. See [scraper docs](docs/scraper/index.md).
- (scraper) A round's carry is read between the running totals around its row, so the first round of a game seen whole is no longer `null`. See [scraper docs](docs/scraper/index.md).
- (scraper) The recorder asks for the score at the first deal after a mid-round seat, instead of leaving the join round's totals unread. See [scraper docs](docs/scraper/index.md).
- (scraper) `contrai-scrape parse` leaves out a table that does not say it is a tournament, as the live gate does, instead of recording its unwatched game. See [scraper docs](docs/scraper/index.md).

## [0.5.0] - 2026-09-17

Observation release: a played game becomes a file. The new `contrai-data` package writes one append-only JSONL record per game, one event per line, and folds it back into rounds; the engine writes records as it plays (`contrai --record`), replays them through its own screens (`contrai replay`) and re-judges them against the real rules (`contrai verify`, per-round `verified` / `partial` / `suspect`); and the scraper is rebuilt around a local `profile.toml` — the v1 browser flow is gone, replaced by a `Spectator`/`Recorder` pair that watches tournament tables unattended on a schedule, behind a checked VPN egress, deployable as a Docker Compose service. The target site's name and DOM vocabulary leave the repository for good.

### Added

- (data) New `contrai-data` package — one append-only JSONL record per game, one event per line, shared by the engine and the scraper. See [data docs](docs/data/index.md).
- (data) `load_game` / `project` — a record folds back into rounds with its contract, tricks and winners re-derived from `contrai-core`. See [data docs](docs/data/index.md).
- (core) `RuleConfig.tournament()` / `PRESETS["tournament"]` — the observed tables' rule set, played clockwise; `contrai --preset tournament` plays it. See [core docs](docs/core/index.md).
- (core) `Deck.stacked(hands)` — build a deck that deals four chosen hands, the inverse of `deal`'s 3-2-3 layout. See [core docs](docs/core/index.md).
- (engine) `contrai --record [DIR]` / `--no-record` and a `record` table knob — the game you just played is written as a `contrai-data` record. See [engine docs](docs/engine/index.md).
- (engine) `Game(players, deal_source=…)` — the dealer and the deal become a seam; `ScriptedDealSource` takes both off a record. Default unchanged. See [engine docs](docs/engine/index.md).
- (engine) `ReplayController` — replays a record through the real engine, so every core rule fires as in a live game. See [engine docs](docs/engine/index.md).
- (engine) Verify verdicts: `verified` / `partial` / `suspect` per round, five mismatch classes, written to `verdicts/<game_id>.json`. See [engine docs](docs/engine/index.md).
- (engine) `verify_record(path)` — replays a record and reports illegal bids and plays, trick-winner, belote and score disagreements. See [engine docs](docs/engine/index.md).
- (engine) `contrai verify PATH... [--json] [--out DIR] [--no-write]` — per-round verdict table, exit 1 on a suspect round. `contrai` gains subcommands; `play` is the default, so every existing invocation is unchanged. See [engine docs](docs/engine/index.md).
- (engine) `contrai replay PATH [--round N]` — step a recorded game through the game's own screens, hands face up: `n` action, `t` trick, `r` round, `p` back, `q` out. See [engine docs](docs/engine/index.md).
- (scraper) `load_profile` — the site's URL, credentials, selectors and wire vocabulary move into a local `profile.toml`; `profile.example.toml` ships the schema. See [scraper docs](docs/scraper/index.md).
- (scraper) `contrai-scrape parse RAW... --profile P` — re-parse a raw wire log into a `contrai-data` record, restoring the forced passes the wire never sends. See [scraper docs](docs/scraper/index.md).
- (scraper) Profile gains `login_start`, the pledge, option-row element, scoreboard and state-resume keys, score-row declarer and winner fields, and a `[recorder]` section. See [scraper docs](docs/scraper/index.md).
- (scraper) `HealthLog` — one JSON line per transition plus a counter heartbeat, on stderr. See [scraper docs](docs/scraper/index.md).
- (scraper) `parse_session(end_reason=…)` — a caller states how a game ended when the wire cannot, e.g. a watchdog's `abandoned`.
- (scraper) `Spectator` — the profile-driven browser walk: login, the first-use pledge, the options and scoreboard panels, the table hop. See [scraper docs](docs/scraper/index.md).
- (scraper) `Recorder` — seats at a tournament table, gates it, watches a whole game and writes one record per game. See [scraper docs](docs/scraper/index.md).
- (scraper) `contrai-scrape run --profile P [--headless] [--max-games N] [--minutes N]` — watch tables unattended, one record per game. See [scraper docs](docs/scraper/index.md).
- (scraper) `contrai-scrape check-profile P` — validate a profile against the live site before a shift starts.
- (scraper) The health log counts and names every socket open and close, so a dropped connection shows in the heartbeat.
- (scraper) Profile `[schedule]` — timezone-aware daily windows, midnight-crossing allowed, with an overrun cap for the game in hand. See [scraper docs](docs/scraper/index.md).
- (scraper) Profile `[egress]` — exit address not home, expected country, route through the tunnel; `check-profile` checks it before opening a browser. See [scraper docs](docs/scraper/index.md).
- (scraper) `[account].email` may read `env:NAME` like the verification code, so one profile can serve any account.
- (scraper) `prune_raw_logs(root, retention_days)` — delete raw logs whose last write is older than the retention; `0` keeps them all.
- (scraper) `RecorderLimits.seat_until_s`, `Recorder(egress=…)` and `SessionSummary.stop_reason` — stop seating at a deadline; a refused egress stops the hop and writes a stalled game `interrupted`.
- (scraper) `contrai-scrape run` runs shifts — no browser outside `[schedule]`, egress checked per session, a raw log per session, exit 3 when a failure budget is spent. See [scraper docs](docs/scraper/index.md).
- (scraper) `deploy/` — Docker Compose deployment where the scraper shares a WireGuard VPN container's network, so its only route is the tunnel. See [install guide](deploy/install.md).
- (scraper) `[browser].screenshot_on_error` — a browser failure saves a PNG and the DOM beside the session's raw log. See [scraper docs](docs/scraper/index.md).
- (scraper) `FrameSource.elapsed` — raw-log panel reads now carry `at`, so a DOM reading can be timed against the frames around it. See [scraper docs](docs/scraper/index.md).
- (scraper) `check-profile` saves the page when a live check fails, under `<raw_root>/raw/`, and the failed line says where. See [scraper docs](docs/scraper/index.md).

### Changed

- The target site's name and DOM vocabulary are retired from every tracked file, including the shipped v0.1.0 scraper bullet; site specifics belong to local configuration only.

### Removed

- **BREAKING:** (scraper) The v1 browser flow — `config` / `session` / `observer` and their eleven exports. Use `Spectator` and `Recorder` with a profile.
- (scraper) Profile keys `selectors.table_row` and `selectors.leave_table` — the server seats you, and the exit control is unrecoverable.
- (scraper) `run.py`, the step-1 notebook and the two site screenshots under `docs/scraper/`.
- (scraper) `jupyter` and `nest-asyncio` dependencies — neither was imported; `uv sync` installs less.

### Fixed

- (core) `Auction` judges double and redouble legality by seat, so a teamless seated player may double and a sealed `Position` auction lists its legal bids.
- (core) `PlayState` reads partners and opponents off the seat, so card legality no longer depends on a player's `Team`.
- (scraper) `contrai-scrape run` stopped by SIGTERM — a service or container stop — now writes the game in hand as `interrupted` instead of losing it.
- (scraper) `contrai-scrape check-profile` reports a missing selector as a `FAIL` line naming its check, and reports the pledge the menu walk actually met.
- (scraper) `contrai-scrape run` and `check-profile` no longer crash opening a real browser: the page's socket handler now survives Playwright's handler wrapping.
- (engine) `contrai verify` no longer calls a round `suspect` when the record never states which side took the last trick; that check reads `partial`.
- (scraper) A panel control covered by a dialog no longer ends the session: every attempt reveals the rails again first. See [scraper docs](docs/scraper/index.md).
- (scraper) A table whose snapshot this profile cannot read is now hopped away from, not fatal; `check-profile` reports it as a failed line.
- (scraper) A round whose declaring side took all eight tricks is recorded as an unannounced slam, not `none`.
- (scraper) The seating gate compares the round both readings share, so a panel that scored a round mid-check no longer refuses a good table.
- (scraper) `contrai-scrape parse` writes one record per table visit, so re-parsing a session's log no longer merges the tables it hopped between. See [scraper docs](docs/scraper/index.md).
- (scraper) The recorder gates the table the page is on: a snapshot naming the table just left is refused as `stale_snapshot`. See [scraper docs](docs/scraper/index.md).
- (scraper) The seating gate no longer refuses a table whose sides are right: a scoreboard column includes the marked belote, read through the new `[wire.fields].side_marked_belote`.
- (engine) A record's `marked` now holds the figures a score sheet carries, multiplier included, and `contrai verify` compares them so — a doubled round no longer reads `suspect`.
- (scraper) The table hop reveals the rails first, so a session that watches a table to its end no longer dies on the hop control.

## [0.4.0] - 2026-09-01

Configurable-table release: the rules of the table become data — a `RuleConfig` of the 22 §9 knobs threaded from the auction through play to the score sheet. All trump joins no trump as a playable regime, a round mark decomposes into made and announced points, seven flow-and-play conventions become switchable, the landing screen edits and remembers the whole setup, and the expert AI bids, plays and doubles under whichever table it sits at — returning a rationale with every decision.

### Added

- (core) `RuleConfig` — frozen dataclass of the 22 table-rule knobs of §9 with its three enums, the `classic` preset and `InvalidRuleConfigError`. No knob changes behaviour yet. See [core docs](docs/core/index.md).
- (core) `PlayState.rules` — the play state carries its `RuleConfig` (default `RuleConfig()`) through `start`, `apply` and `with_hands`; not consulted yet.
- (engine) `Game` and `Round` accept a `RuleConfig` and thread it down to `PlayState`; `score_round` reads it off the round. The default reproduces today's behaviour exactly.
- (engine) `contrai --rules FILE` / `--preset classic` — load the table ruleset from a TOML file or by name (mutually exclusive); unknown keys are rejected. See [engine docs](docs/engine/index.md).
- (core) `AllTrumpRules` — all trump is a playable regime: every suit ranks as trump on the §3.3 scale, only the led suit competes. See [core docs](docs/core/index.md).
- (core) `Auction` runs under a `RuleConfig`: `extended_trump_choices` gates no trump and all trump, and each mode caps at its §5.2 ladder top.
- (engine) No trump and all trump are biddable at a table with `extended_trump_choices = true`; type `nt` / `at` at the prompt. See [engine docs](docs/engine/index.md).
- (engine) All-trump rounds track every K + Q pair and mark 20 each, under the `none` / `single` / `four` regime. See [engine docs](docs/engine/index.md).
- (engine) `mark_made_points`, `mark_announced_points` and `only_announced_points_multiplied` decide what a round marks. See [engine docs](docs/engine/index.md).
- (engine) `any_failure_marks_160`, the two `failed_slam_marks_*` switches and `unannounced_slam_substitute` reshape what a failed or swept round marks.
- (engine) `belote_counts_toward_contract` and `belote_lost_when_contract_fails` decide whether a belote makes the contract and who keeps it.
- (engine) `rounding` — marks are written exact, to the nearest 10, or to the nearest 5; halves round up. Contract success stays exact.
- (engine) `win_on_belote_points_alone` — switched off, Belote cannot carry a team past the target until points from play confirm it. See [engine docs](docs/engine/index.md).
- (core) `Position.next_in(direction)` — the seat's successor either way round the table; `next` stays the anticlockwise shorthand.
- (core) `bookable_values(rules)` and `Auction` gate the Slam family on `solo_slam_available`, `slam_can_be_doubled` and `solo_slam_can_be_doubled`. See [core docs](docs/core/index.md).
- (core) `under_trump_exemption` — a void seat facing an unbeatable opponent cut may discard instead of under-trumping. See [core docs](docs/core/index.md).
- (engine) `turn_direction` — dealer rotation, bidding order and the opening lead all run clockwise when the table asks. See [engine docs](docs/engine/index.md).
- (engine) `reshuffle_every_round` — the deck is shuffled before every deal instead of merely cut.
- (engine) The landing picker offers all seven §9.1 targets and the chosen value lands on the ruleset the game is built under.
- (engine) `solo_slam_gives_the_lead` — the Solo Slam declarer opens trick 1; play then continues in the normal order.
- (engine) `contrai --no-live-score` hides the in-game `Round pts:` row — the running score is now a switchable table aid.
- (engine) A table *setup* — the six rule sections plus `[table_aids]` — reads and writes as one TOML document. See [engine docs](docs/engine/index.md).
- (engine) The landing screen now picks the whole table setup: `[p]` preset, `[f]` load a file, `[l]` live score. See [engine docs](docs/engine/index.md).
- (engine) `[k]` on the setup screen cycles any of the 22 §9 knobs, grouped by subsection; an impossible table is refused inline.
- (engine) The setup a run leaves the landing screen with is remembered and offered back as `last used`. See [engine docs](docs/engine/index.md).
- (core) `PlayObservation.rules` — the seat's view carries the table ruleset, which is public information. See [core docs](docs/core/index.md).
- (engine) `contrai --debug` shows why each AI played what it played — rule, detail and the table knobs it cited, in play order. See [engine docs](docs/engine/index.md).
- (engine) The expert AI's doubling consults the table's Slam switches and its failure convention. See [rule-based AI docs](docs/ai-ladder/rule_based.md).
- (engine) The expert AI bids no trump and all trump off a shared honours table, capped at each mode's ladder top. See [rule-based AI docs](docs/ai-ladder/rule_based.md).
- (engine) The round recap says when a side is past the target but held back by the Belote gate. See [engine docs](docs/engine/index.md).
- (engine) `Round.announced_belotes` — the trick diamond badges only belotes that mark, naming their suit under all trump (`★ Belote ×2 (♣♦)`). See [engine docs](docs/engine/index.md).

### Changed

- (core) **BREAKING:** `ContractBid` accepts all six contract trumps and values to 240; which are bookable is now `Auction`'s call. Use `bookable_suits(rules)`, not `ContractBid.VALID_SUITS`.
- (engine) **BREAKING:** `Round.belote_holder` is gone. Read `belote_pairs` (holder → suits) or `belote_counts_by_side`; `belote_state` is keyed by `(player, suit)`.
- (engine) Round scoring is built from §7.2's made-points and announced-points components; `RoundScore` carries both per side. See [engine docs](docs/engine/index.md).
- (engine) **BREAKING:** `Round.round_scores` / `contract_made` / `unannounced_slam` are read-only properties over the new `Round.round_score`. `scoring.unannounced_slam_substitute` is now `sweep_substitute`.
- (engine) The round recap reads its breakdown off the scored round, so its Scoring rows are the two components and track the table ruleset. See [engine docs](docs/engine/index.md).
- (engine) **BREAKING:** The attack must now out-score the defense to make its contract (§7.5 default); an exact tie fails it. Set `attack_must_outscore_defense = false` for the old behaviour.
- (core) **BREAKING:** Under-trumping is no longer compulsory — §6.2's exemption is the §9 default. Set `under_trump_exemption = false` to restore it.
- (engine) **BREAKING:** `Game.check_game_over()` takes no argument — it reads `rules.target_score`, whose default is now 2000, not 1500.
- (engine) **BREAKING:** `RichView.show_landing(setup)` takes and returns a `TableSetup`, not a target score. The target is now a ruleset knob.
- (engine) **BREAKING:** AI strategies return `BidDecision` / `CardDecision` carrying a `Rationale`, not a bare `Bid` / `Card`. Read `.bid` / `.card`. See [rule-based AI docs](docs/ai-ladder/rule_based.md).

### Fixed

- (engine) The expert AI plays no trump and all trump correctly — it no longer treats spades as trump nor cashes an ace a Jack beats. See [rule-based AI docs](docs/ai-ladder/rule_based.md).
- (engine) `_estimate_tricks` reads each mode's own ladder, so four aces no longer estimate a sweep at all trump.
- (engine) The expert AI no longer doubles every Slam regardless of its hand — a Slam is judged on whether the defense expects a trick.
- (engine) The expert AI no longer burns a trump when the under-trump exemption leaves it a plain card to discard.
- (engine) The recap's Outcome table credits a belote to the side that *held* it, so a transfer to the defense no longer rewrites the play tally.
- (core) The over-trump obligation ranks candidates with `trick_rank`, so an off-suit discard can no longer raise the bar at all trump.
- (engine) A no-trump contract renders as `NT` / `No Trump` instead of `NoTrump No Trump`, and its bid cell no longer overflows the history column.
- (core) `TrumpVariant` spells out `No Trump` / `All Trump`, so AI rationale and debug lines no longer read `NoTrump`.
- (engine) The trick panels grow to fit their belote badges, so a second badge row no longer crops the `Won: …` / `→ …` footer.
- (engine) **BREAKING:** `view.on_belote_announced(player, kind, suit, round_)` takes the announced pair's suit, so the log names it instead of all trump's `AT`.

## [0.3.0] - 2026-08-15

Typed-and-sealed release: seats, sides and contract trumps become values rather than strings (`Position`, `TeamSide`, `Suit`/`TrumpVariant`), the trick rules sit behind a single `TrumpRules` seam, `PlayObservation` is fully sealed and the played-out round lives entirely on the core `PlayState`; the CLI gains `--debug`/`--seed`/`--autoplay`, and no-trump and Slam-family scoring are brought in line with the domain reference.

### Added

- (core) `TrumpRules` — one sealed rules object per contract regime, resolved by `rules_for(contract_suit)`, answering trumpness, points, in-suit ranking, trick competition and belote. A future variant is a new leaf, not a sweep over call sites. See [core docs](docs/core/index.md).
- (core) `TrickRecord` — the completed-trick value: an immutable four-record tuple that knows its `led_suit` and its `winner(trump_suit)`, returning the winning play record rather than just the seat.
- (core) `is_trump(card_suit, contract_suit)` and `trump_suits(contract_suit)` — the single answer to "is this card trump under this contract", plus `Card.is_trump(trump_suit)` sugar.
- (core) **BREAKING:** `Position` seat enum — anticlockwise `next` / `partner` / `opponents` / `is_teammate`, strict parsing, French seat names. `BasePlayer.position` is a `Position`, no longer a free-form string.
- (core) `TeamSide` enum (`NS` / `EW`) and `Position.team_side` — team identity as a value, the key every score mapping uses. Not a `StrEnum`, so a leftover name key misses loudly instead of resolving by accident.
- (core) `PlayState.card_points_by_side` and `trick_counts_by_side` — what each side has captured, derived from the play history and scored through the contract's `TrumpRules`. The raw pile only, so a finished round sums to 152, not 162.
- (core) `card_queries.py` — `count_suit` / `cards_of_suit` / `has_suit` / `has_card` over any `Iterable[Card]`, so `Hand` and the play path's frozen tuples read through one implementation.
- (core) `seal_bid(bid)` — projects a bid onto its bidder's seat. `Bid` is now generic over its actor, so an auction holds `Bid[BasePlayer]` and an observation `Bid[Position]`.
- (core, engine) A game can be built from an unseated roster: `Game([p1, p2, p3, p4])` seats four positionless players in anticlockwise order. A half-seated list is refused rather than completed.
- (engine) `contrai --debug / --seed / --autoplay` — face-up debug view, diagnostics logged to `contrai-debug.log`, reproducible deals, and unattended 4-AI autoplay. See [engine docs](docs/engine/index.md).

### Changed

- (core) **BREAKING:** Card suits and contract trumps are two types. `Suit` holds the four card-bearing suits, `NO_TRUMP` / `ALL_TRUMP` move to the new `TrumpVariant`, and `ContractSuit` is their union. `Card` rejects a non-`Suit` with `InvalidCardError`.
- (core) **BREAKING:** All-trump is no longer bookable — `ContractBid.VALID_SUITS` drops it, so the auction offers 65 opening contracts instead of 78.
- (core) **BREAKING:** `Card` is pure identity. `Card.is_trump` / `get_points` / `get_order` and its class-level tables are gone; ask the contract's `TrumpRules` via `rules_for(contract_suit)` instead.
- (core) **BREAKING:** `PlayObservation` is fully sealed — no live player is reachable from it by any path. `observation.player` becomes `observation.position`, `contract` is an `ObservedContract` naming seats, trick records are `ObservedPlay`, and `bids` holds `Bid[Position]`.
- (core) `PlayState.completed_tricks` and `PlayObservation.completed_tricks` hold `TrickRecord` values instead of bare four-play tuples. `TrickRecord` subclasses `tuple`, so sequence consumers keep working unchanged.
- (engine) **BREAKING:** Every team score is keyed by `TeamSide` instead of the team's name string — `RoundScore.scores`, `Round.round_scores`, `Game.scores`, `GameOverStatus`. Rewording a display label can no longer break a lookup.
- (engine) **BREAKING:** Seating, dealer rotation, team formation and the AI's partner reasoning flow through `Position`; the seat-order list, hardcoded partner map and position-string scans are gone.
- (engine) **BREAKING:** The view's trick hooks receive a sequence of core `Play` records instead of a `Trick`. A `Play` unpacks exactly like `Trick.get_plays()` returned, so in-progress and completed tricks reach the screens as one type.
- (engine) The card-point rule is implemented once: round scoring, the in-game "Round pts" line and the recap all read `PlayState.card_points_by_side`. Every number is unchanged; the running total now refreshes a frame earlier.
- (engine) Round scoring reads the authoritative core play state rather than the view-facing mirrors. A malformed trick history now fails loudly instead of silently scoring 0–0.
- (analyzer) **BREAKING:** The probability and bidding stack is an importable `contrai_analyzer` package — import `contrai_analyzer.models` / `.engine` / `.bidding`, not `src.*`. Dashboard behaviour is unchanged, and it stays independent of `contrai-core`.
- (scraper) **BREAKING:** The scraper is an importable `contrai_scraper` package launched by the `contrai-scrape` console script, split into `session` / `observer` / `config` / `cli`. `python main.py` is gone.

### Removed

- (engine) **BREAKING:** `Round`'s trick mirror — `tricks`, `current_trick`, `team_tricks`, `last_trick_winner`, and `play_all_tricks`' return value. The played-out round lives entirely on `Round.play_state`. Core's `Trick` is untouched.
- (core) **BREAKING:** `Hand.copy()`, `Hand.count_rank()`, `Hand.is_complete()` and `Hand.__getitem__` — callerless once `PlayState.legal_actions` became the legality oracle. A hand is a bag, not a sequence; write `list(hand)` for a positional view.
- (core) **BREAKING:** `Team.get_partner`, `Team.contains_player`, `Team.total_score` and `Team.add_points`. `Team` is now the roster plus its display name; ask `Position` for pairings and `Game.scores` for totals.
- (core) **BREAKING:** `CARD_SUITS` — `tuple(Suit)` is the same tuple now. `CONTRACT_SUITS` is the new constant for the wider "anything a contract can name" set.

### Fixed

- (core) No-trump rounds score on their own card-point table. `NoTrumpRules` reused the plain off-trump scale, so a no-trump deck held 120 card points instead of 152 and contracts above 130 were unmakeable. The ace is now worth 19 at no trump.
- (core) An all-trump contract raises instead of quietly playing out as a no-trump one. The variant is still unimplemented; it just no longer answers "no card is trump" when the right answer is "every card is".
- (core) Suits render as their display name wherever one is embedded in text — a contract reads `100 Spades by North` instead of `100 Suit.SPADES by North`.
- (engine) The in-game "Last trick" panel is numbered with the trick it actually shows; at the trick-won pause it read one too high.
- (engine) The AI no longer hands the opponents a Ten it did not have to — it discards its cheapest card instead of emptying its shortest suit. Over 300 rounds that concedes 36% fewer points on those discards.
- (engine) The AI no longer spends a trump on a trick a plain card would have taken, keeping trump back when both opponents are proven void. The inference reaches defenders too, not just the declaring side.
- (engine) Under a no-trump contract the AI no longer records seats as "void in No Trump" — a suit no card can be held in — so its void map stays clean.
- (engine) Doubled Slam-family rounds mark the right amount. Only the announced half takes the multiplier — the flat substitute that stands in for the trick pile does not — so a doubled Slam is 750 and a redoubled one 1250, against 1000 and 2000 before; Solo Slam reads 1500 and 2500 instead of 2000 and 4000.
- (engine) A declarer who sweeps all eight tricks without announcing anything now marks the 500 substitute of the Solo Slam that was there for the taking. Only a sweep split with the partner marks 250, where both did before.

## [0.2.0] - 2026-07-25

Hardening release: the play phase moves into the core as an immutable `PlayState` state machine with an imperfect-information `PlayObservation` for AI strategies, the expert AI bids and plays from sounder rules, and the whole TUI took a review pass.

### Added

- (core) `PlayState` play-phase state machine, the play-side sibling of `Auction`: an
  immutable, trick-by-trick state that owns the follow/trump legality rules, enforces turn order and the new `OUT_OF_TURN`/`CARD_NOT_IN_HAND` violation reasons through `apply`, and can be forked onto replacement hands via `with_hands` for future search-based AIs.
- (core) `PlayObservation` imperfect-information view: the projection of a `PlayState` that a single player is allowed to see (own hand, public trick history, legal cards), the input surface for AI card-play strategies.
- (engine) The expert AI's card play now reasons from sound card tracking: fallen cards and per-seat voids (trump and plain suits alike) are derived from the public trick history, with careful inference — any failure to follow records a void, but a seat discarding behind its master partner is not read as trump-void. On that foundation the AI stops pulling trumps once both opponents are known void in trump (remaining unseen trumps can only sit in partner's hand), preserves master cards behind a winning partner by giving the next-highest card instead(partner's Ace promotes its Ten to suit master — the Ten is kept for a later trick, trump-led tricks included), and anticipates opponent ruffs — when an opponent still to play is proven void in the led suit and may still hold trump, it stops piling points behind a winning partner and contests a losing trick with the smallest card that beats the current best rather than the fattest.

### Changed

- (engine) Card-play strategies now receive a single frozen `PlayObservation` — the seat's own hand, the public trick history, and its legal cards — and derive any card  tracking from it, so a strategy is sealed off from another seat's hand by construction through what it is handed; sealing the live player refs on `Play` is a noted follow-up.
- (engine) The trick loop is now driven by the core `PlayState`: `Round` seeds an  immutable play-phase state at the start of play, derives the legal cards from it, and mirrors the players' hands and the current trick from it each play; card-play legality moved to `contrai-core` wholesale. An absent or illegal card now raises  `IllegalPlayError` (`CARD_NOT_IN_HAND`) instead of being silently skipped.
- (engine) Unify the internal bid representation on core `Bid`/`Auction` objects and  remove the legacy wire-format bridge — the rule-based AI and the bidding view now operate directly on typed `Bid` objects. Behaviour is unchanged.
- (engine) The expert AI now resolves its best (contract, suit) pair once per bidding turn — the duplicated best-contract scans in the overbid check and the initial-bid builder are folded into a single helper that also owns the suit tie-break.

### Removed

- (engine) The `initialize_card_tracking` / `update_card_tracking` hooks on  `CardPlayStrategy` / `AiPlayer` (public since 0.1.0) — card tracking is now derived from the observation rather than pushed to per-strategy state each play.

### Fixed

- (engine) Expert AI partner-support escalation: every supporting turn re-added the seat's full complement (+10 per external ace, +10 for the trump complement) on top of the *standing* contract, so partners alternately raised each other far past their combined strength (an 80 opening ratcheting to 160+, at which point the opponents' double heuristic armed itself on the inflated value), and a seat could even "support" its own bid after an opponent overbid. Support is now capped at a team ceiling — partner's opening bid plus the supporter's complement, announced once — and a seat never supports a suit it opened itself.
- (engine) Landing screen now labels the three AI seats `AI · expert` instead of `AI · medium` — the bots play the expert strategy, which is the only level wired today.
- (engine) Expert AI suit tie-break: with several suits tied for the best contract, the AI always fell back to Spades — even when Spades never met the bidding table — and ignored the belote preference when more than one tied suit held a belote. It now picks among the tied suits only, preferring belote holders.
- (engine) The "Unrecognized bid" notice now suggests the cheapest raise the auction still allows (e.g. `'100 h'` once 90 stands) instead of a fixed `'80 h'`, dropping the numeric example entirely once only Slam-family raises remain.
- (engine) A game no longer ends without a winner when both teams finish a round level at or above the target score: the tie is sudden death — tiebreaker rounds are dealt until one team leads, the round recap announcing each one — so the game-over banner always names a winning team.
- (core) Illegal-play errors now name the acting seat: `PlayState.apply` attaches a `<position> card play` context to every `IllegalPlayError`, so rejection diagnostics say who misplayed as well as which card and why.

## [0.1.0] - 2026-06-21

First playable release: a complete CLI Contrée engine backed by a shared domain model, plus the standalone hand analyzer and the spectator-mode scraper.

### Added

- (core) Shared domain model and the single source of truth for game types: `Suit`/`Rank` enums with point values, frozen value-object `Card`, `Deck`, `Hand` query API, `Team`, `BasePlayer`, the `Bid` hierarchy, `Contract`, `Trick` (with `get_current_winner`), the typed `SlamLevel` enum, and a `ContraiError`-rooted exception hierarchy.
- (engine) Playable CLI game engine — `Player`/`HumanPlayer`/`AiPlayer` over `BasePlayer`, `Game`/`Round` orchestration, an `Auction`-driven bidding flow, the expert `AiPlayer` bidding table (80–160) and card-play strategy (trump coverage, over-trump-when-led, partner-master trump conservation), and round scoring with the Belote/Rebelote bonus.
- (engine) Rich terminal UI — round/trick panels, bidding-history and event-log views, the hand panel, and a round recap split into a factual Outcome table and rolled-up Scoring.
- (analyzer) Streamlit opening-hand strength dashboard built on the suit-agnostic `SuitSlot` abstraction — hypergeometric distribution plots and a bidding truth-table.
- (scraper) Playwright spectator-mode scraper v1 for the target site: login, Online → Spectator → Contree → Tournament navigation, seat identification, and round-counter polling.

[Unreleased]: https://github.com/valmathieu/ContrAI/compare/v0.6.0...HEAD
[0.6.0]: https://github.com/valmathieu/ContrAI/compare/v0.5.0...v0.6.0
[0.5.0]: https://github.com/valmathieu/ContrAI/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/valmathieu/ContrAI/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/valmathieu/ContrAI/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/valmathieu/ContrAI/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/valmathieu/ContrAI/releases/tag/v0.1.0

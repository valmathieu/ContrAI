# contrai-stats

Statistics over a corpus of ContrAI game records, and the report plates drawn from them. Its first
report is the **duo report**: two plates on the games two players shared a side in, every figure
drawn next to the same figure over the whole corpus.

## Module map

Source lives at `packages/contrai-stats/src/contrai_stats/`:

| Module          | Contents                                                                                  |
| --------------- | ----------------------------------------------------------------------------------------- |
| `facts.py`      | What one side did in each scored round, read off a projected `RoundRecord`: `SideRound` (its `Opening`, the contract it `Played`, the contracts it defended, its points margin), `side_rounds`, and the per-game tally `GameLine` / `game_line`; the bins (`OPENING_BINS`, `HEIGHT_BINS`) |
| `selection.py`  | `Catalog` — a read-only view of a root's `catalog.sqlite` — with `resolve` (a player by id or display name), `duo_games` and `games`; `Player`, `CatalogGame`, `DuoGame`, `PlayerLookupError` |
| `aggregate.py`  | `Tally` (openings and contracts counted one way for everyone), `DuoReport` / `duo_report`, `CorpusReference` / `corpus_reference` / `cached_corpus_reference`, and the small shared figures (`rolling`, `box_stats`, `rate`, `shares`) |
| `labels.py`     | `Labels` — every word the plates print, in English and French, and the numbers in each language's form |
| `plates/`       | `draw_duo` / `plate_paths`, the profile and performance plates, and their shared look (`style.py`) |
| `cli.py`        | The `contrai-stats` command |

Everything above is re-exported from `contrai_stats/__init__.py`.

## Drawing a duo's plates

The report reads a records root through its catalog, so build that first:

```bash
uv run contrai catalog ROOT
uv run contrai-stats duo A B --root ROOT                 # English plates
uv run contrai-stats duo A B --root ROOT --lang fr       # French plates
```

`A` and `B` are player ids or display names, resolved as `contrai catalog --player` resolves them:
an id is tried first, and a display name several ids carried is refused with the candidate ids
listed. The command writes two PNG files and prints their paths:

```
duo-<a>-<b>-1-profile.png       how they play
duo-<a>-<b>-2-performance.png   what it earns
```

| Option         | Default                  | Meaning |
| -------------- | ------------------------ | ------- |
| `--root ROOT`  | `$CONTRAI_HOME/records`  | The records root; a `games/` directory stands for its parent |
| `--out DIR`    | `$CONTRAI_HOME/reports`  | Where the plates go — never into the corpus |
| `--lang en|fr` | `en`                     | The plates' language; file names do not change with it |
| `--window N`   | `20`                     | Games per rolling mean |

The command exits 1, with a message saying what to do, when the root has no catalog or one of
another schema, when a player is unknown or ambiguous, when the two never sat on the same side, and
when none of their records can be read. A record the catalog lists but that has since gone missing
or become unreadable is skipped and counted rather than fatal: the catalog is a derived index, and
one stale entry must not sink the report.

**Privacy.** The plates name real players. They are written outside the repository by default, and
nothing in this package — code, tests or docs — holds a real id or display name: names are read
from the local catalog at run time, and the tests play made-up players.

## The two plates

**Profile** (2 × 3 panels) — who declares, and how that moves over time; how many contracts a game
holds when it is won or lost (box plots against the corpus); the level of each player's first bid;
the heights of the contracts played; the trumps in the declarer's hand.

**Performance** (4 × 3 panels) — games won, points margin per deal, and attack and defence over time;
the final margins; an average game won or lost (contracts taken, made, failed, opponents' contracts
set, doubles given and taken); success rate by height; what each opening level leads to in the
auction; opening the auction versus bidding over an opponent; the path from opening level to
contract played; precision over time, its distribution, and by height.

Each panel carries a caption that says how to read it. Colour follows the entity everywhere — first
player blue, second orange, pair aqua, corpus grey — and every chart has a single y-axis.

## Definitions

The facts are read off each round's **score line** — its declarer, contract terms and outcome —
rather than off the contract the projection derives from the auction: the outcome is a judgement
about the scored contract, so the contract it judges must come from the same line.

| Figure | Definition |
| ------ | ---------- |
| Opening level | The side's first contract bid in the round, whether it opened the auction or bid over an opponent; binned 80 / 90 / 100 / 110 / 120+ |
| Opened | That first bid was the auction's first contract bid |
| Kept | The contract finally played is the side's |
| Contract height | Binned 80 … 130, 140+, Slam |
| Precision | `min(card points incl. last-trick bonus, 162) + the side's belote − announced value`, numeric contracts only |
| Double given / taken | The opponents' / the side's own contract ended doubled or redoubled |
| Attack | Share of the side's contracts made |
| Defence | Share of the opponents' contracts that failed |

Counting rules:

- A round with no score line is skipped. A passed-out round counts as a deal with nothing played.
- A **held** contract (a tie whose points wait for the next contract) counts as played but neither
  made nor failed — so neither an attack success nor a defence success.
- Rates over fewer than 10 cases (`MIN_CASES`) are not drawn.
- Rolling means sum counts and totals over the window rather than averaging per-game ratios, so a
  game with seven contracts weighs more than a game with one.
- The corpus counts **every side of every catalogued game** as one observation, exactly as the duo's
  side is one; game-level figures (deals per game, contracts per game won or lost) use the sides of
  finished games only.

## The corpus cache

The corpus figures need every record read — about 80 seconds for 23,000 games — so
`cached_corpus_reference` keeps them in `<root>/stats-corpus-reference.json`, beside the catalog.
The cache is keyed on the catalog's `built_at` stamp and on `STATS_VERSION`: rebuild the catalog and
the next report recomputes it; change what a fact or a tally means and bump `STATS_VERSION` so stale
figures are never read back. A torn, outdated or unreadable cache is recomputed; one that cannot be
written is reported and the figures used anyway. With the cache warm, a duo report takes a few
seconds.

## Why a separate package

The plates need matplotlib and numpy, and nothing that plays or observes games should: the engine
and the scraper depend on `contrai-data`, and so does this package — beside them, never on top of
them. Its computation (`facts`, `selection`, `aggregate`) never imports matplotlib, so the same
per-round facts can serve later comparisons, such as an AI's bidding against the human corpus.

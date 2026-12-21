# ContrAI

AI research project studying the French card game *Coinche* (a.k.a. *Contrée*).

## Layout

A [uv workspace](https://docs.astral.sh/uv/concepts/projects/workspaces/) with six packages under `packages/`:

| Package            | Description                                                                                                                                                                       |
| ------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `contrai-core`     | Shared domain model — `Suit`/`Rank` enums, `Card`, `Deck`, `Hand`, `Team`, `BasePlayer`, the `Bid` hierarchy (`PassBid`/`ContractBid`/`DoubleBid`/`RedoubleBid`), `Contract`, `Trick`, and exceptions. |
| `contrai-data`     | The game-record format: one append-only JSONL file per game, its codec, reader and projection, the verdicts, and the `catalog.sqlite` index over a corpus.                        |
| `contrai-engine`   | Game engine on top of `contrai-core`: `Player`/`HumanPlayer`/`AiPlayer`, `Game` / `Round` orchestration, CLI controller and view.                                                 |
| `contrai-analyzer` | Streamlit dashboard for opening-hand strength analysis. Independent of `contrai-core` by design (uses its own `SuitSlot` abstraction).                                            |
| `contrai-scraper`  | Playwright spectator-mode scraper for online Coinche games.                                                                                                                       |
| `contrai-stats`    | Statistics over a records corpus and the report plates drawn from them (`contrai-stats duo A B` draws a duo's profile and performance plates against the corpus).                 |

## Setup

Requires **Python 3.14**. Dependency management via [uv](https://docs.astral.sh/uv/).

The root `pyproject.toml` declares a `contrai-workspace` project that depends on all the members, so a single `uv sync` installs them editable along with their test extras and the docs group:

```bash
uv sync

uv run --package contrai-engine main.py            # run the engine CLI
uv run --package contrai-analyzer streamlit run main.py
```

## Documentation

See [`docs/`](docs/) for the architecture overview, per-package documentation, and diagram sources (PlantUML for sequence/class diagrams, Mermaid for everything else).

## Docs site

The narrative docs and per-package API reference are published with [MkDocs Material](https://squidfunk.github.io/mkdocs-material/).

```bash
uv run mkdocs serve   # live preview at http://127.0.0.1:8000
uv run mkdocs build   # render the static site into site/ (gitignored)
```

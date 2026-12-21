# contrai-stats

Statistics over a corpus of ContrAI game records, and the report plates drawn from them.

It reads a records root through `contrai-data` — the catalog (`catalog.sqlite`) to select games,
the records themselves for every per-round fact — and never writes into it, except for one cache
file of corpus-wide reference figures next to the catalog.

Depends on `contrai-core`, `contrai-data`, `matplotlib` and `numpy`. Nothing in the engine or the
scraper depends on it.

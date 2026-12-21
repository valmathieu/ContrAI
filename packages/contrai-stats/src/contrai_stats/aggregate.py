"""A duo's figures, and the corpus figures they are compared against.

Two products come out of this module, both built from the per-round facts
of :mod:`contrai_stats.facts`:

- a :class:`DuoReport` — one :class:`GameStats` per game the duo played
  together, in time order, plus a :class:`Tally` per player and one for
  the pair;
- a :class:`CorpusReference` — the same :class:`Tally` over every side of
  every catalogued game, plus game lines split by result.

The two share one :class:`Tally` type on purpose: a figure drawn for a
player, for the pair and for the corpus is then *the same computation*
over different rounds, and the plates can never compare a duo's number
with a corpus number defined slightly differently.

**The corpus cache.** The corpus pass reads every record — about a minute
and a half for 23,000 games — so its result is cached next to the
catalog, in ``<root>/stats-corpus-reference.json``, keyed on the
catalog's build stamp and on :data:`STATS_VERSION`. Rebuild the catalog
and the cache follows; change what a fact or a tally means and bump
:data:`STATS_VERSION` so stale figures are never read back.
"""

from __future__ import annotations

import json
import os
from collections import Counter
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field, fields
from enum import Enum
from pathlib import Path
from typing import Any, Final

import numpy as np
from contrai_core import TeamSide

from contrai_data import RecordFormatError, load_game

from .facts import GameLine, Opening, Played, game_line, side_rounds
from .selection import Catalog, Player

#: Bumped by hand whenever a fact or a tally changes meaning, so a corpus
#: cache written by an older definition is recomputed instead of read.
STATS_VERSION: Final = 1

#: The cache file's name, under the records root.
CACHE_NAME: Final = "stats-corpus-reference.json"

#: The two results a finished game gives a side.
RESULTS: tuple[str, ...] = ("won", "lost")

#: Keys of the "opened vs intervened" counters.
OPENED, INTERVENED = "opened", "intervened"

#: Precision is histogrammed in 10-point buckets, the outer ones open:
#: everything at or below -100 shares the first, at or above +100 the last.
PRECISION_BUCKETS: tuple[int, ...] = tuple(range(-100, 101, 10))

#: Trump counts from this many up share one bar.
TRUMPS_CAP: Final = 6

#: Rates over fewer cases than this are not shown: one round more or less
#: would swing them by several points.
MIN_CASES: Final = 10


def precision_bucket(value: int) -> int:
    """The :data:`PRECISION_BUCKETS` bucket a precision falls in.

    Args:
        value: A precision, in points.

    Returns:
        The bucket's lower edge, clamped to ``[-100, 100]``.
    """

    return max(-100, min(100, 10 * (value // 10)))


def _counter() -> Counter[str]:
    """A fresh string-keyed counter — a dataclass field default."""

    return Counter()


@dataclass(slots=True)
class Tally:
    """Counts over a set of openings and contracts played.

    Every counter is keyed by text — a bin, a bucket, a count — so a tally
    round-trips through JSON unchanged.

    Attributes:
        opening_n: First contract bids, by opening level.
        opening_kept: Of those, the ones whose side played the contract.
        opened_n: First contract bids that opened the auction
            (:data:`OPENED`) or bid over an opponent (:data:`INTERVENED`).
        opened_kept: Of those, kept.
        opened_made: Of those, kept and made.
        path_n: Kept contracts by ``"<opening level>><height>"``.
        path_made: Of those, made.
        height_n: Contracts played, by height.
        height_made: Of those, made.
        height_failed: Of those, failed.
        precision_sum: Precision summed, by height.
        precision_n: Contracts with a precision, by height.
        precision_hist: Contracts by precision bucket.
        trumps: Suit contracts by trumps in the declarer's hand, capped at
            :data:`TRUMPS_CAP`.
        trumps_sum: Trumps summed, uncapped.
        trumps_n: Suit contracts with a known hand.
        value_sum: Numeric contract values summed.
        value_n: Numeric contracts.
    """

    opening_n: Counter[str] = field(default_factory=_counter)
    opening_kept: Counter[str] = field(default_factory=_counter)
    opened_n: Counter[str] = field(default_factory=_counter)
    opened_kept: Counter[str] = field(default_factory=_counter)
    opened_made: Counter[str] = field(default_factory=_counter)
    path_n: Counter[str] = field(default_factory=_counter)
    path_made: Counter[str] = field(default_factory=_counter)
    height_n: Counter[str] = field(default_factory=_counter)
    height_made: Counter[str] = field(default_factory=_counter)
    height_failed: Counter[str] = field(default_factory=_counter)
    precision_sum: Counter[str] = field(default_factory=_counter)
    precision_n: Counter[str] = field(default_factory=_counter)
    precision_hist: Counter[str] = field(default_factory=_counter)
    trumps: Counter[str] = field(default_factory=_counter)
    trumps_sum: int = 0
    trumps_n: int = 0
    value_sum: int = 0
    value_n: int = 0

    def add_opening(self, opening: Opening) -> None:
        """Count one side's first contract bid of a round.

        Args:
            opening: The bid and where it led.
        """

        kind = OPENED if opening.opened else INTERVENED
        self.opening_n[opening.level] += 1
        self.opened_n[kind] += 1
        if opening.kept:
            self.opening_kept[opening.level] += 1
            self.opened_kept[kind] += 1
            self.path_n[f"{opening.level}>{opening.final}"] += 1
        if opening.made:
            self.opened_made[kind] += 1
            self.path_made[f"{opening.level}>{opening.final}"] += 1

    def add_played(self, played: Played) -> None:
        """Count one contract played.

        Args:
            played: The contract.
        """

        self.height_n[played.height] += 1
        self.height_made[played.height] += played.made
        self.height_failed[played.height] += played.failed
        if played.precision is not None:
            self.precision_sum[played.height] += played.precision
            self.precision_n[played.height] += 1
            self.precision_hist[str(precision_bucket(played.precision))] += 1
        if played.trumps is not None:
            self.trumps[str(min(played.trumps, TRUMPS_CAP))] += 1
            self.trumps_sum += played.trumps
            self.trumps_n += 1
        if played.value is not None:
            self.value_sum += played.value
            self.value_n += 1

    @property
    def openings(self) -> int:
        """First contract bids counted."""

        return sum(self.opening_n.values())

    @property
    def played(self) -> int:
        """Contracts played counted."""

        return sum(self.height_n.values())

    @property
    def made(self) -> int:
        """Contracts made."""

        return sum(self.height_made.values())

    @property
    def failed(self) -> int:
        """Contracts failed."""

        return sum(self.height_failed.values())

    @property
    def precision_mean(self) -> float | None:
        """Mean precision over numeric contracts, or ``None`` with none."""

        count = sum(self.precision_n.values())
        return sum(self.precision_sum.values()) / count if count else None

    def to_json(self) -> dict[str, Any]:
        """The tally as JSON-ready data.

        Returns:
            One entry per field.
        """

        return {f.name: getattr(self, f.name) for f in fields(self)}

    @classmethod
    def from_json(cls, data: Mapping[str, Any]) -> Tally:
        """Rebuild a tally from :meth:`to_json` data.

        Args:
            data: The data.

        Returns:
            The tally.

        Raises:
            KeyError: If a field is missing.
        """

        return cls(
            **{
                f.name: Counter(data[f.name]) if isinstance(data[f.name], dict) else data[f.name]
                for f in fields(cls)
            }
        )


@dataclass(frozen=True, slots=True)
class GameStats:
    """One game the duo played together, from the duo's side.

    Attributes:
        game_id: The game.
        created_at: When it started, ISO 8601 UTC.
        result: ``"won"``, ``"lost"``, or ``None`` when unknown.
        final_margin: The duo's final total minus the opponents', or
            ``None`` when the totals are unknown.
        line: The duo's game line.
        round_margin: Points marked minus the opponents', summed over the
            scored rounds (``line.deals`` of them).
        taken_by: Contracts played, by declarer's player id.
        made_by: Of those, made.
        precision_sum_by: Precision summed, by declarer's player id.
        precision_n_by: Numeric contracts, by declarer's player id.
    """

    game_id: str
    created_at: str
    result: str | None
    final_margin: int | None
    line: GameLine
    round_margin: int
    taken_by: Mapping[str, int]
    made_by: Mapping[str, int]
    precision_sum_by: Mapping[str, int]
    precision_n_by: Mapping[str, int]


#: The key of the pair's tally in :attr:`DuoReport.tallies`.
PAIR: Final = "pair"


@dataclass(frozen=True, slots=True)
class DuoReport:
    """Everything the plates show about one duo.

    Attributes:
        first: One player.
        second: The other.
        games: The games they played together, oldest first.
        tallies: A tally per player id, and the pair's under :data:`PAIR`.
        skipped: Games the catalog lists but whose record could not be
            read.
    """

    first: Player
    second: Player
    games: tuple[GameStats, ...]
    tallies: Mapping[str, Tally]
    skipped: tuple[str, ...]

    @property
    def deals(self) -> int:
        """Scored rounds over every game."""

        return sum(game.line.deals for game in self.games)

    def finished(self, result: str) -> tuple[GameStats, ...]:
        """The games with one result.

        Args:
            result: ``"won"`` or ``"lost"``.

        Returns:
            Those games, oldest first.
        """

        return tuple(game for game in self.games if game.result == result)


def duo_report(catalog: Catalog, first: Player, second: Player) -> DuoReport:
    """Build a duo's report from its records.

    Args:
        catalog: The open catalog.
        first: One player.
        second: The other.

    Returns:
        The report. A record that is missing or unreadable is skipped and
        listed, not fatal: the catalog is a derived index, and one stale
        entry must not sink the rest.
    """

    tallies = {first.id: Tally(), second.id: Tally(), PAIR: Tally()}
    games: list[GameStats] = []
    skipped: list[str] = []
    for duo in catalog.duo_games(first, second):
        try:
            record = load_game(duo.game.path)
        except (RecordFormatError, OSError):
            skipped.append(duo.game.game_id)
            continue
        rounds = side_rounds(record, duo.side)
        taken_by: Counter[str] = Counter()
        made_by: Counter[str] = Counter()
        precision_sum_by: Counter[str] = Counter()
        precision_n_by: Counter[str] = Counter()
        for round_ in rounds:
            if round_.opening is not None:
                opener = duo.seats[round_.opening.position]
                tallies[opener].add_opening(round_.opening)
                tallies[PAIR].add_opening(round_.opening)
            if round_.played is not None:
                declarer = duo.seats[round_.played.declarer]
                tallies[declarer].add_played(round_.played)
                tallies[PAIR].add_played(round_.played)
                taken_by[declarer] += 1
                made_by[declarer] += round_.played.made
                if round_.played.precision is not None:
                    precision_sum_by[declarer] += round_.played.precision
                    precision_n_by[declarer] += 1
        totals = duo.game.totals
        games.append(
            GameStats(
                game_id=duo.game.game_id,
                created_at=duo.game.created_at,
                result=duo.game.results[duo.side],
                final_margin=(
                    None
                    if totals is None
                    else totals[duo.side] - totals[duo.side.opponent]
                ),
                line=game_line(rounds),
                round_margin=sum(round_.margin for round_ in rounds),
                taken_by=dict(taken_by),
                made_by=dict(made_by),
                precision_sum_by=dict(precision_sum_by),
                precision_n_by=dict(precision_n_by),
            )
        )
    return DuoReport(
        first=first,
        second=second,
        games=tuple(games),
        tallies=tallies,
        skipped=tuple(skipped),
    )


@dataclass(slots=True)
class CorpusReference:
    """The corpus figures a duo is compared against.

    Counted over every side of every catalogued game — each team of each
    game is one observation, exactly as a duo's side is.

    Attributes:
        built_at: The catalog build these figures were computed from.
        version: The :data:`STATS_VERSION` that computed them.
        games: Games read.
        skipped: Games listed but unreadable.
        tally: Openings and contracts over every side.
        results: Sides of finished games, by result.
        lines: Game-line fields summed over those sides, by result.
        taken_hist: Those sides by contracts taken in the game, by result.
    """

    built_at: str
    version: int
    games: int = 0
    skipped: int = 0
    tally: Tally = field(default_factory=Tally)
    results: Counter[str] = field(default_factory=_counter)
    lines: dict[str, Counter[str]] = field(
        default_factory=lambda: {result: Counter() for result in RESULTS}
    )
    taken_hist: dict[str, Counter[str]] = field(
        default_factory=lambda: {result: Counter() for result in RESULTS}
    )

    def per_game(self, result: str, name: str) -> float | None:
        """A game-line field's mean per side-game with one result.

        Args:
            result: ``"won"`` or ``"lost"``.
            name: A :class:`~contrai_stats.GameLine` field.

        Returns:
            The mean, or ``None`` when no game had that result.
        """

        count = self.results[result]
        return self.lines[result][name] / count if count else None

    def to_json(self) -> dict[str, Any]:
        """The reference as JSON-ready data.

        Returns:
            One entry per field, the tally nested.
        """

        return {
            "built_at": self.built_at,
            "version": self.version,
            "games": self.games,
            "skipped": self.skipped,
            "tally": self.tally.to_json(),
            "results": self.results,
            "lines": self.lines,
            "taken_hist": self.taken_hist,
        }

    @classmethod
    def from_json(cls, data: Mapping[str, Any]) -> CorpusReference:
        """Rebuild a reference from :meth:`to_json` data.

        Args:
            data: The data.

        Returns:
            The reference.

        Raises:
            KeyError: If a field is missing.
            TypeError: If one has the wrong shape.
        """

        return cls(
            built_at=data["built_at"],
            version=data["version"],
            games=data["games"],
            skipped=data["skipped"],
            tally=Tally.from_json(data["tally"]),
            results=Counter(data["results"]),
            lines={result: Counter(data["lines"][result]) for result in RESULTS},
            taken_hist={result: Counter(data["taken_hist"][result]) for result in RESULTS},
        )


#: Called as ``progress(done, total)`` while the corpus is read.
Progress = Callable[[int, int], None]


def corpus_reference(catalog: Catalog, progress: Progress | None = None) -> CorpusReference:
    """Compute the corpus figures from every catalogued record.

    Args:
        catalog: The open catalog.
        progress: Called every 500 games and at the end, if given.

    Returns:
        The reference, stamped with the catalog's build.
    """

    reference = CorpusReference(built_at=catalog.built_at, version=STATS_VERSION)
    games = catalog.games()
    for done, game in enumerate(games, start=1):
        try:
            record = load_game(game.path)
        except (RecordFormatError, OSError):
            reference.skipped += 1
        else:
            reference.games += 1
            for side in TeamSide:
                rounds = side_rounds(record, side)
                for round_ in rounds:
                    if round_.opening is not None:
                        reference.tally.add_opening(round_.opening)
                    if round_.played is not None:
                        reference.tally.add_played(round_.played)
                result = game.results[side]
                if result in RESULTS:
                    line = game_line(rounds)
                    reference.results[result] += 1
                    reference.lines[result].update(line.as_dict())
                    reference.taken_hist[result][str(line.taken)] += 1
        if progress is not None and (done % 500 == 0 or done == len(games)):
            progress(done, len(games))
    return reference


class CacheStatus(Enum):
    """How :func:`cached_corpus_reference` got its figures.

    Members:
        HIT: Read back from a cache matching the catalog and the version.
        REBUILT: Computed, and the cache rewritten.
        UNWRITABLE: Computed, but the cache could not be written; the
            next run computes again.
    """

    HIT = "hit"
    REBUILT = "rebuilt"
    UNWRITABLE = "unwritable"


def cache_path(root: Path | str) -> Path:
    """Where a records root's corpus cache lives.

    Args:
        root: The records root.

    Returns:
        ``<root>/stats-corpus-reference.json``.
    """

    return Path(root) / CACHE_NAME


def _read_cache(path: Path, built_at: str) -> CorpusReference | None:
    """The cached reference, if it is readable and current."""

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if data["built_at"] != built_at or data["version"] != STATS_VERSION:
            return None
        return CorpusReference.from_json(data)
    except (OSError, ValueError, KeyError, TypeError):
        # Missing, torn or of an older shape: all mean "compute it again".
        return None


def cached_corpus_reference(
    catalog: Catalog, progress: Progress | None = None
) -> tuple[CorpusReference, CacheStatus]:
    """The corpus figures, from the cache when it is current.

    Args:
        catalog: The open catalog.
        progress: Passed to :func:`corpus_reference` on a miss.

    Returns:
        The reference, and how it was obtained.
    """

    path = cache_path(catalog.root)
    cached = _read_cache(path, catalog.built_at)
    if cached is not None:
        return cached, CacheStatus.HIT
    reference = corpus_reference(catalog, progress)
    try:
        # Written beside and swapped in, so a reader never sees half a file.
        scratch = path.with_suffix(".tmp")
        scratch.write_text(json.dumps(reference.to_json()), encoding="utf-8")
        os.replace(scratch, path)
    except OSError:
        return reference, CacheStatus.UNWRITABLE
    return reference, CacheStatus.REBUILT


# ----------------------------------------------------------------------
# Small figures the plates share
# ----------------------------------------------------------------------


def rate(count: float, total: float, min_cases: int = MIN_CASES) -> float | None:
    """A percentage, or ``None`` over too few cases to mean anything.

    Args:
        count: The cases that qualify.
        total: All cases.
        min_cases: The fewest cases a rate is shown for.

    Returns:
        ``100 * count / total``, or ``None`` when ``total < min_cases``.
    """

    return None if total < min_cases or total == 0 else 100 * count / total


def shares(counts: Mapping[str, int], keys: Sequence[str]) -> list[float]:
    """Each key's share of the total, in percent.

    Args:
        counts: Counts by key; keys outside ``keys`` still count in the
            total.
        keys: The keys to report, in order.

    Returns:
        One percentage per key; all zeros when nothing was counted.
    """

    total = sum(counts.values())
    return [100 * counts.get(key, 0) / total if total else 0.0 for key in keys]


def rolling(
    games: Sequence[GameStats],
    count: Callable[[GameStats], float],
    total: Callable[[GameStats], float],
    window: int,
) -> list[float | None]:
    """A ratio over the last ``window`` games, at every game.

    Summing counts and totals over the window, rather than averaging
    per-game ratios, weights each game by how many cases it holds: a game
    with one contract does not count as much as one with seven.

    Args:
        games: The games, oldest first.
        count: The numerator a game contributes.
        total: The denominator a game contributes.
        window: Games per window.

    Returns:
        One value per game: ``None`` before the first full window or over
        a window whose total is zero.
    """

    out: list[float | None] = []
    for index in range(len(games)):
        if index < window - 1:
            out.append(None)
            continue
        span = games[index - window + 1 : index + 1]
        denominator = sum(total(game) for game in span)
        out.append(sum(count(game) for game in span) / denominator if denominator else None)
    return out


@dataclass(frozen=True, slots=True)
class BoxStats:
    """A box plot's figures.

    Attributes:
        p10: 10th percentile — the lower whisker.
        q1: First quartile.
        median: Median.
        q3: Third quartile.
        p90: 90th percentile — the upper whisker.
        mean: Mean.
    """

    p10: float
    q1: float
    median: float
    q3: float
    p90: float
    mean: float


def box_stats(values: Iterable[float]) -> BoxStats:
    """Box-plot figures of a sample.

    Args:
        values: The sample; must not be empty.

    Returns:
        Percentiles 10, 25, 50, 75 and 90 (linear interpolation) and the
        mean.

    Raises:
        ValueError: If the sample is empty.
    """

    sample = np.asarray(list(values), dtype=float)
    if sample.size == 0:
        raise ValueError("box_stats needs at least one value")
    p10, q1, median, q3, p90 = np.percentile(sample, [10, 25, 50, 75, 90])
    return BoxStats(
        p10=float(p10), q1=float(q1), median=float(median), q3=float(q3),
        p90=float(p90), mean=float(sample.mean()),
    )


def expand(histogram: Mapping[str, int]) -> list[int]:
    """A histogram of integer keys as the sample it counts.

    Args:
        histogram: Count by integer-as-text key.

    Returns:
        Each key repeated by its count, keys in numeric order.
    """

    return [
        int(key)
        for key in sorted(histogram, key=int)
        for _ in range(histogram[key])
    ]


def line_mean(games: Sequence[GameStats], name: str) -> float | None:
    """A game-line field's mean over games.

    Args:
        games: The games.
        name: A :class:`~contrai_stats.GameLine` field.

    Returns:
        The mean, or ``None`` over no game.
    """

    return sum(getattr(game.line, name) for game in games) / len(games) if games else None

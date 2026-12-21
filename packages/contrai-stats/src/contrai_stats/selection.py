"""Which games a report covers, read off a records root's catalog.

The catalog (``catalog.sqlite``, built by ``contrai catalog``) is the
corpus's index: who sat where, when each game was played, which side won,
the final totals, and where each record lives. A report uses it to
*select* games and nothing else — every per-round fact comes from the
record itself (:mod:`contrai_stats.facts`).

The catalog is opened read-only through a URI, as
:func:`contrai_data.player_games` does: a plain ``connect`` would create
an empty database if the file vanished in between, and a report must
never write into a corpus.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from types import TracebackType
from typing import Any, Self

from contrai_core import Position, TeamSide
from contrai_data import CATALOG_SCHEMA_VERSION, CatalogError, catalog_path


class PlayerLookupError(LookupError):
    """A player argument matched no player, or more than one.

    Attributes:
        query: The id or display name that was looked up.
        candidates: The ids a display name matched, when it matched
            several; empty when it matched none.
    """

    def __init__(self, query: str, candidates: tuple[str, ...] = ()) -> None:
        """Build the error.

        Args:
            query: The id or display name that was looked up.
            candidates: The ids an ambiguous display name matched.
        """

        self.query = query
        self.candidates = candidates
        if candidates:
            message = (
                f"{query!r} is the display name of several players: "
                f"{', '.join(candidates)}; pass an id instead"
            )
        else:
            message = f"No player with id or display name {query!r} in the catalog"
        super().__init__(message)


@dataclass(frozen=True, slots=True)
class Player:
    """A player known to the catalog.

    Attributes:
        id: The player's stable id.
        name: The most recent display name the id carried.
    """

    id: str
    name: str


@dataclass(frozen=True, slots=True)
class CatalogGame:
    """One catalogued game, as a report needs it.

    Attributes:
        game_id: The game's id.
        path: Its record file.
        created_at: When it started, ISO 8601 UTC.
        results: ``"won"`` or ``"lost"`` per side, ``None`` when the
            winner is unknown.
        totals: The final totals per side, or ``None`` when unknown.
    """

    game_id: str
    path: Path
    created_at: str
    results: Mapping[TeamSide, str | None]
    totals: Mapping[TeamSide, int] | None


@dataclass(frozen=True, slots=True)
class DuoGame:
    """A game two players sat in on the same side.

    Attributes:
        game: The game.
        side: The side they shared.
        seats: Each of the two seats, to the id of the player in it.
    """

    game: CatalogGame
    side: TeamSide
    seats: Mapping[Position, str]


_GAMES = """
SELECT g.game_id, g.path, g.created_at, g.total_ns, g.total_ew,
       (SELECT max(result) FROM seats WHERE game_id = g.game_id AND side = 'NS'),
       (SELECT max(result) FROM seats WHERE game_id = g.game_id AND side = 'EW')
FROM games g
"""

_DUO = """
SELECT a.game_id, a.side, a.position, b.position
FROM seats a
JOIN seats b ON b.game_id = a.game_id AND b.side = a.side AND b.player_id = ?
WHERE a.player_id = ?
"""

_LATEST_NAME = """
SELECT s.name FROM seats s JOIN games g USING (game_id)
WHERE s.player_id = ?
ORDER BY g.created_at DESC, g.game_id DESC
LIMIT 1
"""

#: The catalog's seat and side tokens. Spelled out here rather than
#: imported, since only these four and two strings ever appear in it.
_POSITION = {"N": Position.NORTH, "W": Position.WEST, "S": Position.SOUTH, "E": Position.EAST}
_SIDE = {"NS": TeamSide.NS, "EW": TeamSide.EW}


class Catalog:
    """A read-only view of a records root's catalog.

    Use as a context manager, or call :meth:`close`::

        with Catalog(root) as catalog:
            games = catalog.duo_games(catalog.resolve("a"), catalog.resolve("b"))

    Attributes:
        root: The records root.
        built_at: When the catalog was built, ISO 8601 UTC — the key the
            corpus cache is checked against.
    """

    def __init__(self, root: Path | str) -> None:
        """Open the catalog of ``root``.

        Args:
            root: The records root holding ``catalog.sqlite``.

        Raises:
            FileNotFoundError: If the root has no catalog. None is
                created.
            CatalogError: If the file is not a catalog, or one of another
                schema version.
        """

        self.root = Path(root)
        path = catalog_path(self.root)
        if not path.is_file():
            raise FileNotFoundError(f"No catalog at {path}")
        self._connection = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)
        try:
            try:
                schema = self._connection.execute("PRAGMA user_version").fetchone()[0]
            except sqlite3.DatabaseError as exc:
                raise CatalogError(f"{path} is not a catalog: {exc}") from exc
            if schema != CATALOG_SCHEMA_VERSION:
                raise CatalogError(
                    f"{path} has schema version {schema}, this build reads "
                    f"{CATALOG_SCHEMA_VERSION}; rebuild it"
                )
            (self.built_at,) = self._connection.execute(
                "SELECT value FROM meta WHERE key = 'built_at'"
            ).fetchone()
            self._games = self._read_games()
        except BaseException:
            self._connection.close()
            raise

    def _read_games(self) -> dict[str, CatalogGame]:
        """Every catalogued game, by id."""

        games: dict[str, CatalogGame] = {}
        rows: list[Any] = self._connection.execute(_GAMES).fetchall()
        for game_id, path, created_at, total_ns, total_ew, ns, ew in rows:
            games[game_id] = CatalogGame(
                game_id=game_id,
                path=self.root / path,
                created_at=created_at,
                results={TeamSide.NS: ns, TeamSide.EW: ew},
                totals=(
                    None
                    if total_ns is None or total_ew is None
                    else {TeamSide.NS: total_ns, TeamSide.EW: total_ew}
                ),
            )
        return games

    def close(self) -> None:
        """Close the connection. Idempotent."""

        self._connection.close()

    def __enter__(self) -> Self:
        """Enter the context manager.

        Returns:
            This catalog.
        """

        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        """Close the connection, however the block was left."""

        self.close()

    def resolve(self, query: str) -> Player:
        """Find a player by id, or else by display name.

        An id is tried first: ids are stable, and a display name can be
        reused or changed. A display name that several ids carried is
        refused rather than guessed.

        Args:
            query: A player id or a display name.

        Returns:
            The player, with the most recent display name its id carried.

        Raises:
            PlayerLookupError: If nothing matches, or a display name
                matches several ids.
        """

        known = self._connection.execute(
            "SELECT 1 FROM seats WHERE player_id = ? LIMIT 1", (query,)
        ).fetchone()
        if known is not None:
            return Player(id=query, name=self._latest_name(query))
        ids = tuple(
            row[0]
            for row in self._connection.execute(
                "SELECT DISTINCT player_id FROM seats "
                "WHERE name = ? AND player_id IS NOT NULL ORDER BY player_id",
                (query,),
            )
        )
        if len(ids) != 1:
            raise PlayerLookupError(query, ids if len(ids) > 1 else ())
        return Player(id=ids[0], name=self._latest_name(ids[0]))

    def _latest_name(self, player_id: str) -> str:
        """The display name an id carried in its most recent game."""

        (name,) = self._connection.execute(_LATEST_NAME, (player_id,)).fetchone()
        return name

    def duo_games(self, first: Player, second: Player) -> tuple[DuoGame, ...]:
        """The games two players sat in on the same side.

        Args:
            first: One player.
            second: The other.

        Returns:
            The games, oldest first (ties broken by game id).
        """

        duo = []
        rows: list[Any] = self._connection.execute(_DUO, (second.id, first.id)).fetchall()
        for game_id, side, first_seat, second_seat in rows:
            duo.append(
                DuoGame(
                    game=self._games[game_id],
                    side=_SIDE[side],
                    seats={
                        _POSITION[first_seat]: first.id,
                        _POSITION[second_seat]: second.id,
                    },
                )
            )
        return tuple(sorted(duo, key=lambda d: (d.game.created_at, d.game.game_id)))

    def games(self) -> tuple[CatalogGame, ...]:
        """Every catalogued game.

        Returns:
            The games, oldest first (ties broken by game id).
        """

        return tuple(sorted(self._games.values(), key=lambda g: (g.created_at, g.game_id)))

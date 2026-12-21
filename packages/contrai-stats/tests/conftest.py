"""Shared fixtures for the ``contrai-stats`` suite.

Two things live here. An autouse redirect of ``CONTRAI_HOME``: the
default records root and the default report directory both resolve under
it, and a test suite must never read or write the developer's real
``~/.contrai`` (CLAUDE.md §10). And :class:`GameBuilder`, which spells out
small synthetic games — every player in them is made up, so no real id or
display name ever enters the repository.

Like ``contrai-data``'s, this directory deliberately has **no**
``__init__.py``: a second ``tests`` package carrying a ``conftest.py``
would register as ``tests.conftest`` twice and abort a whole-workspace
``uv run pytest``. That is also why the builder is handed out as a
fixture instead of being imported by name.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path

import pytest
from contrai_core import (
    Card,
    ContractBid,
    ContractSuit,
    DoubleBid,
    PassBid,
    Position,
    Rank,
    RuleConfig,
    SlamLevel,
    Suit,
    TeamSide,
)

from contrai_data import (
    FORMAT,
    BidMade,
    ContractTerms,
    EndReason,
    GameEnded,
    GameEvent,
    GameRecord,
    GameStarted,
    HandsDerivation,
    Header,
    RecordSource,
    RecordWriter,
    RoundDealt,
    RoundOutcome,
    RoundScored,
    Ruleset,
    ScoreSource,
    Seat,
    SeatKind,
    SideMark,
    SlamOutcome,
    game_path,
    project,
)

TS = "2026-09-10T18:18:15Z"

N, W, S, E = Position.NORTH, Position.WEST, Position.SOUTH, Position.EAST

#: One suit per seat: North the spades, West the hearts, South the
#: diamonds, East the clubs. A segregated deal makes "trumps in the
#: declarer's hand" readable by eye — North declaring spades holds 8.
_SUIT_OF = dict(zip(Position, Suit, strict=True))


@pytest.fixture(autouse=True)
def contrai_home(tmp_path, monkeypatch):
    """Point ``CONTRAI_HOME`` at a scratch directory for every test.

    Returns:
        The scratch home directory.
    """

    home = tmp_path / "contrai-home"
    home.mkdir()
    monkeypatch.setenv("CONTRAI_HOME", str(home))
    return home


def deal() -> dict[Position, tuple[Card, ...]]:
    """The 32-card deck split one suit per seat."""

    return {
        position: tuple(Card(suit, rank) for rank in Rank)
        for position, suit in _SUIT_OF.items()
    }


class GameBuilder:
    """Spells out synthetic rounds and games.

    Every method returns plain ``contrai-data`` events, so what a test
    feeds the code under test is exactly what a real record would hold.
    """

    N, W, S, E = N, W, S, E

    @staticmethod
    def contract_round(
        number: int,
        declarer: Position,
        value: int | SlamLevel,
        suit: ContractSuit,
        outcome: RoundOutcome,
        *,
        taken: tuple[int, int] = (0, 0),
        belote: tuple[int, int] = (0, 0),
        marked: tuple[int, int] = (0, 0),
        multiplier: int = 1,
        auction: Sequence[tuple[Position, int | SlamLevel | None]] | None = None,
        hands: Mapping[Position, tuple[Card, ...]] | None = None,
    ) -> list[GameEvent]:
        """A round where ``declarer`` plays ``value`` ``suit``.

        Args:
            number: The round number.
            declarer: The seat that won the auction.
            value: The contract's value.
            suit: The contract's trump.
            outcome: How the score line resolved it.
            taken: Card points taken, NS then EW.
            belote: Belote points, NS then EW.
            marked: Points marked this round, NS then EW (as ``made``).
            multiplier: 1, 2 (doubled) or 4 (redoubled).
            auction: Contract bids before the winning one, as
                ``(seat, value)``; ``None`` value is a pass. The winning
                bid, then a double when ``multiplier > 1``, then passes
                close it.
            hands: The deal; the segregated :func:`deal` by default.

        Returns:
            The round's ``round_dealt``, bids and ``round_scored``.
        """

        bids: list = []
        for seat, bid_value in auction or ():
            bids.append(
                PassBid(player=seat)
                if bid_value is None
                else ContractBid(player=seat, value=bid_value, suit=suit)
            )
        bids.append(ContractBid(player=declarer, value=value, suit=suit))
        if multiplier > 1:
            bids.append(DoubleBid(player=declarer.next))
        closer = bids[-1].player
        seat = closer.next
        for _ in range(3):
            bids.append(PassBid(player=seat))
            seat = seat.next
        events: list[GameEvent] = [
            RoundDealt(
                round=number,
                dealer=E,
                hands=dict(hands) if hands is not None else deal(),
                hands_derivation=HandsDerivation.SELF_PLAY,
                ts=TS,
            )
        ]
        events += [
            BidMade(round=number, seq=seq, position=bid.player, bid=bid, think_ms=None, ts=TS)
            for seq, bid in enumerate(bids, start=1)
        ]
        events.append(
            RoundScored(
                round=number,
                outcome=outcome,
                declarer=declarer,
                contract=ContractTerms(value=value, suit=suit, multiplier=multiplier),
                taken={TeamSide.NS: taken[0], TeamSide.EW: taken[1]},
                belote={TeamSide.NS: belote[0], TeamSide.EW: belote[1]},
                announcements={TeamSide.NS: 0, TeamSide.EW: 0},
                carried_over={TeamSide.NS: 0, TeamSide.EW: 0},
                marked={
                    TeamSide.NS: SideMark(made=marked[0], announced=0),
                    TeamSide.EW: SideMark(made=marked[1], announced=0),
                },
                totals=None,
                last_trick=None,
                slam=SlamOutcome.NONE,
                source=ScoreSource.ENGINE,
                ts=TS,
            )
        )
        return events

    @staticmethod
    def passed_round(number: int) -> list[GameEvent]:
        """A round all four seats passed.

        Args:
            number: The round number.

        Returns:
            The round's ``round_dealt``, four passes and its score line.
        """

        events: list[GameEvent] = [
            RoundDealt(
                round=number,
                dealer=E,
                hands=deal(),
                hands_derivation=HandsDerivation.SELF_PLAY,
                ts=TS,
            )
        ]
        events += [
            BidMade(
                round=number, seq=seq, position=seat, bid=PassBid(player=seat),
                think_ms=None, ts=TS,
            )
            for seq, seat in enumerate(Position, start=1)
        ]
        events.append(
            RoundScored(
                round=number,
                outcome=RoundOutcome.ALL_PASS,
                declarer=None,
                contract=None,
                taken={TeamSide.NS: 0, TeamSide.EW: 0},
                belote={TeamSide.NS: 0, TeamSide.EW: 0},
                announcements={TeamSide.NS: 0, TeamSide.EW: 0},
                carried_over={TeamSide.NS: 0, TeamSide.EW: 0},
                marked={
                    TeamSide.NS: SideMark(made=0, announced=0),
                    TeamSide.EW: SideMark(made=0, announced=0),
                },
                totals=None,
                last_trick=None,
                slam=SlamOutcome.NONE,
                source=ScoreSource.ENGINE,
                ts=TS,
            )
        )
        return events

    @staticmethod
    def unscored_round(number: int) -> list[GameEvent]:
        """A round dealt and bid, with no score line.

        Args:
            number: The round number.

        Returns:
            The round's ``round_dealt`` and one contract bid.
        """

        return [
            RoundDealt(
                round=number,
                dealer=E,
                hands=deal(),
                hands_derivation=HandsDerivation.SELF_PLAY,
                ts=TS,
            ),
            BidMade(
                round=number, seq=1, position=N,
                bid=ContractBid(player=N, value=80, suit=Suit.SPADES),
                think_ms=None, ts=TS,
            ),
        ]

    @staticmethod
    def game(
        rounds: Sequence[list[GameEvent]],
        *,
        game_id: str = "engine-20260910T181815Z-000000",
        created_at: str = TS,
        seats: Mapping[Position, tuple[str, str]] | None = None,
        winner: TeamSide | None = None,
        totals: tuple[int, int] | None = None,
    ) -> list[GameEvent]:
        """A whole game's events.

        Args:
            rounds: The rounds' events, in order.
            game_id: The game's id.
            created_at: When it started.
            seats: Seat to ``(player id, display name)``; made-up
                ``p-n``/``p-w``/… players by default.
            winner: The winning side, or ``None`` for an interrupted game.
            totals: Final totals, NS then EW.

        Returns:
            Header, ``game_started``, the rounds, ``game_ended``.
        """

        seats = seats or {
            position: (f"p-{position.value[0].lower()}", f"Player {position.value[0]}")
            for position in Position
        }
        events: list[GameEvent] = [
            Header(
                format=FORMAT,
                source=RecordSource.ENGINE,
                generator="contrai-engine 0.6.0",
                game_id=game_id,
                created_at=created_at,
            ),
            GameStarted(
                ruleset=Ruleset(preset="classic", config=RuleConfig()),
                seats={
                    position: Seat(
                        id=player_id, name=name, account=None, kind=SeatKind.HUMAN, level=None
                    )
                    for position, (player_id, name) in seats.items()
                },
                observed_from=None,
                ts=TS,
            ),
        ]
        for round_events in rounds:
            events += round_events
        events.append(
            GameEnded(
                totals=(
                    None
                    if totals is None
                    else {TeamSide.NS: totals[0], TeamSide.EW: totals[1]}
                ),
                winner=winner,
                reason=EndReason.TARGET_REACHED if winner else EndReason.INTERRUPTED,
                ts=TS,
            )
        )
        return events

    @staticmethod
    def record(events: Sequence[GameEvent]) -> GameRecord:
        """Project events into a :class:`~contrai_data.GameRecord`.

        Args:
            events: A game's events.

        Returns:
            The projected game.
        """

        return project(events)

    @staticmethod
    def write(root: Path, events: Sequence[GameEvent]) -> Path:
        """Write a game's events under a records root.

        Args:
            root: The records root.
            events: The game's events, header first.

        Returns:
            The record file.
        """

        header = events[0]
        assert isinstance(header, Header)
        path = game_path(root, header.game_id)
        with RecordWriter(path) as writer:
            for event in events:
                writer.write(event)
        return path


@pytest.fixture
def build() -> type[GameBuilder]:
    """The synthetic-game builder.

    Returns:
        :class:`GameBuilder` itself; its methods are static.
    """

    return GameBuilder

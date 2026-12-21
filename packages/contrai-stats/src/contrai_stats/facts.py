"""What one side did in each round of a recorded game.

Everything a report counts is derived here, from a projected
:class:`~contrai_data.RoundRecord`, one side at a time — and nothing here
knows about players, games won or lost, plotting, or the corpus. Keeping
the facts that small is what makes them cheap to test by hand and safe to
reuse: the duo report, the corpus reference and any later comparison of
an AI's play against the human corpus all count the same things.

**Which contract is "the" contract.** The facts read the round's score
line — its ``declarer``, its ``contract`` terms and its ``outcome`` —
rather than the contract the projection derives from the auction. The
outcome is a judgement *about the scored contract*, so the declarer and
the value it is compared against must come from the same line; the two
only disagree on records the verifier already flags.

**Definitions** (also spelled out in ``docs/stats/index.md``):

- *Opening level* — the side's first contract bid in the round, whether
  it opened the auction or bid over an opponent.
- *Kept* — the contract finally played is the side's.
- *Precision* — card points taken (last-trick bonus included, capped at
  :data:`CARD_POINTS_CAP`) plus the side's belote, minus the announced
  value; only for numeric contracts, a Slam has no margin to measure.
- *Double given / taken* — the opponents' / the side's own contract
  ended doubled or redoubled.
- A *held* contract (a tie whose points wait for the next round) counts
  as played but neither made nor failed; a round with no score line is
  no round at all.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, fields

from contrai_core import ContractBid, Position, SlamLevel, Suit, TeamSide
from contrai_data import GameRecord, RoundOutcome, RoundRecord

#: Opening levels, as bins: every first bid from 120 up shares the last
#: one, because so few auctions open that high that separate bars would
#: be noise.
OPENING_BINS: tuple[str, ...] = ("80", "90", "100", "110", "120+")

#: Contract heights, as bins: 140 and up share one, and the two
#: all-tricks contracts share :data:`SLAM_BIN`.
HEIGHT_BINS: tuple[str, ...] = ("80", "90", "100", "110", "120", "130", "140+", "slam")

#: The height bin of a Slam or Solo Slam contract.
SLAM_BIN = "slam"

#: Card points in a deal, last-trick bonus included. A side that sweeps
#: the tricks is credited more than this by some score sources; precision
#: caps at it so a sweep does not read as a 90-point safety margin.
CARD_POINTS_CAP = 162


def opening_bin(value: int | SlamLevel) -> str:
    """The :data:`OPENING_BINS` bin of a first contract bid.

    Args:
        value: The bid's value — a number, or a Slam level.

    Returns:
        ``"120+"`` for 120 and up or a Slam, else the value as text.
    """

    if isinstance(value, SlamLevel) or value >= 120:
        return "120+"
    return str(value)


def height_bin(value: int | SlamLevel) -> str:
    """The :data:`HEIGHT_BINS` bin of a contract played.

    Args:
        value: The contract's value — a number, or a Slam level.

    Returns:
        :data:`SLAM_BIN` for a Slam, ``"140+"`` for 140 and up, else the
        value as text.
    """

    if isinstance(value, SlamLevel):
        return SLAM_BIN
    if value >= 140:
        return "140+"
    return str(value)


@dataclass(frozen=True, slots=True)
class Opening:
    """A side's first contract bid in a round, and where it led.

    Attributes:
        position: The seat that bid it.
        level: Its :data:`OPENING_BINS` bin.
        opened: Whether it was the auction's first contract bid — the
            side opened rather than bid over an opponent.
        kept: Whether the side ended up playing the contract.
        final: The :data:`HEIGHT_BINS` bin of the contract played, when
            kept; ``None`` otherwise.
        made: Whether the side kept the contract and made it.
    """

    position: Position
    level: str
    opened: bool
    kept: bool
    final: str | None
    made: bool


@dataclass(frozen=True, slots=True)
class Played:
    """The side's own contract in a scored round.

    Attributes:
        declarer: The seat that won the auction.
        height: Its :data:`HEIGHT_BINS` bin.
        value: The numeric value, or ``None`` for a Slam.
        made: Whether it was made.
        failed: Whether it failed. Both are false for a held contract.
        precision: Points taken plus belote minus the value; ``None`` for
            a Slam.
        trumps: Trumps in the declarer's hand as dealt, for a suit
            contract with known hands; ``None`` otherwise.
        doubled: Whether it ended doubled or redoubled.
    """

    declarer: Position
    height: str
    value: int | None
    made: bool
    failed: bool
    precision: int | None
    trumps: int | None
    doubled: bool


@dataclass(frozen=True, slots=True)
class SideRound:
    """What one side did in one scored round.

    Attributes:
        number: The round's number in its record.
        opening: The side's first contract bid, or ``None`` if it never
            bid a contract.
        played: The side's own contract, or ``None`` if it did not play
            one.
        defended: Whether the opponents played a contract.
        defended_set: Whether they did, and it failed.
        double_given: Whether the opponents' contract ended doubled or
            redoubled.
        margin: Points the side marked this round minus the opponents'.
    """

    number: int
    opening: Opening | None
    played: Played | None
    defended: bool
    defended_set: bool
    double_given: bool
    margin: int


def side_round(round_: RoundRecord, side: TeamSide) -> SideRound | None:
    """Derive one side's facts from one round.

    Args:
        round_: A projected round.
        side: The side to describe.

    Returns:
        The facts, or ``None`` when the round has no score line — an
        unscored round says nothing about what a contract was worth.
    """

    score = round_.score
    if score is None:
        return None
    declarer, terms = score.declarer, score.contract
    if declarer is None or terms is None:
        declarer = terms = None
    kept = declarer is not None and declarer.team_side is side
    made = score.outcome is RoundOutcome.MADE
    failed = score.outcome is RoundOutcome.FAILED

    played = None
    if declarer is not None and terms is not None and kept:
        value = terms.value if isinstance(terms.value, int) else None
        precision = None
        if value is not None:
            precision = min(score.taken[side], CARD_POINTS_CAP) + score.belote[side] - value
        trumps = None
        hand = round_.hands.get(declarer)
        # A No Trump or All Trump contract has no single trump suit to
        # count, and an observed round can lack the declarer's hand.
        if isinstance(terms.suit, Suit) and hand:
            trumps = sum(card.suit is terms.suit for card in hand)
        played = Played(
            declarer=declarer,
            height=height_bin(terms.value),
            value=value,
            made=made,
            failed=failed,
            precision=precision,
            trumps=trumps,
            doubled=terms.multiplier >= 2,
        )

    contracts = [bid for bid in round_.auction if isinstance(bid, ContractBid)]
    mine = [bid for bid in contracts if bid.player.team_side is side]
    opening = None
    if mine:
        first = mine[0]
        opening = Opening(
            position=first.player,
            level=opening_bin(first.value),
            opened=contracts[0] is first,
            kept=played is not None,
            final=played.height if played is not None else None,
            made=played is not None and made,
        )

    defended = declarer is not None and terms is not None and not kept
    mark, theirs = score.marked[side], score.marked[side.opponent]
    return SideRound(
        number=round_.number,
        opening=opening,
        played=played,
        defended=defended,
        defended_set=defended and failed,
        double_given=defended and terms is not None and terms.multiplier >= 2,
        margin=(mark.made + mark.announced) - (theirs.made + theirs.announced),
    )


def side_rounds(record: GameRecord, side: TeamSide) -> tuple[SideRound, ...]:
    """Every scored round of a game, seen from one side.

    Args:
        record: A projected game.
        side: The side to describe.

    Returns:
        One entry per scored round, in record order.
    """

    rounds = (side_round(round_, side) for round_ in record.rounds)
    return tuple(round_ for round_ in rounds if round_ is not None)


@dataclass(frozen=True, slots=True)
class GameLine:
    """One side's tally over a game.

    Attributes:
        deals: Scored rounds, passed-out ones included.
        taken: Contracts the side played.
        made: Of those, made.
        failed: Of those, failed.
        opponents: Contracts the opponents played.
        opponents_set: Of those, failed.
        doubles_given: Opponents' contracts that ended doubled.
        doubles_taken: The side's contracts that ended doubled.
    """

    deals: int = 0
    taken: int = 0
    made: int = 0
    failed: int = 0
    opponents: int = 0
    opponents_set: int = 0
    doubles_given: int = 0
    doubles_taken: int = 0

    def as_dict(self) -> dict[str, int]:
        """The tally as a field-name-to-count mapping.

        Returns:
            One entry per field, in declaration order.
        """

        return {field.name: getattr(self, field.name) for field in fields(self)}


#: The :class:`GameLine` field names, in declaration order.
GAME_LINE_FIELDS: tuple[str, ...] = tuple(field.name for field in fields(GameLine))


def game_line(rounds: Iterable[SideRound]) -> GameLine:
    """Tally one side's rounds of one game.

    Args:
        rounds: The side's rounds of the game, from :func:`side_rounds`.

    Returns:
        The tally.
    """

    counts = dict.fromkeys(GAME_LINE_FIELDS, 0)
    for round_ in rounds:
        counts["deals"] += 1
        if round_.played is not None:
            counts["taken"] += 1
            counts["made"] += round_.played.made
            counts["failed"] += round_.played.failed
            counts["doubles_taken"] += round_.played.doubled
        counts["opponents"] += round_.defended
        counts["opponents_set"] += round_.defended_set
        counts["doubles_given"] += round_.double_given
    return GameLine(**counts)


def precisions(rounds: Sequence[SideRound]) -> list[int]:
    """The precision of every numeric contract the side played.

    Args:
        rounds: The side's rounds.

    Returns:
        One margin per numeric contract, in round order.
    """

    return [
        round_.played.precision
        for round_ in rounds
        if round_.played is not None and round_.played.precision is not None
    ]

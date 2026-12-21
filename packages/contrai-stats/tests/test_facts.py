"""Per-round facts: what one side did, read off a projected round."""

import pytest
from contrai_core import Card, Rank, SlamLevel, Suit, TeamSide, TrumpVariant

from contrai_data import RoundOutcome
from contrai_stats.facts import (
    GAME_LINE_FIELDS,
    SLAM_BIN,
    GameLine,
    game_line,
    height_bin,
    opening_bin,
    precisions,
    side_round,
    side_rounds,
)

NS, EW = TeamSide.NS, TeamSide.EW


def one_round(build, events):
    """The single round of a game made of ``events``."""

    (round_,) = build.record(build.game([events])).rounds
    return round_


class TestBins:
    @pytest.mark.parametrize(
        ("value", "expected"),
        [(80, "80"), (110, "110"), (120, "120+"), (160, "120+"), (SlamLevel.SLAM, "120+")],
    )
    def test_opening(self, value, expected):
        assert opening_bin(value) == expected

    @pytest.mark.parametrize(
        ("value", "expected"),
        [(80, "80"), (130, "130"), (140, "140+"), (180, "140+"),
         (SlamLevel.SOLO_SLAM, SLAM_BIN)],
    )
    def test_height(self, value, expected):
        assert height_bin(value) == expected


class TestPlayed:
    def test_a_made_contract_belongs_to_the_declaring_side_only(self, build):
        round_ = one_round(build, build.contract_round(
            1, build.N, 100, Suit.SPADES, RoundOutcome.MADE, taken=(120, 42)))
        ours, theirs = side_round(round_, NS), side_round(round_, EW)
        assert ours.played.made and not ours.played.failed
        assert ours.played.declarer is build.N
        assert ours.played.height == "100" and ours.played.value == 100
        assert theirs.played is None and theirs.defended and not theirs.defended_set

    def test_precision_adds_the_sides_belote_and_caps_card_points(self, build):
        round_ = one_round(build, build.contract_round(
            1, build.S, 80, Suit.SPADES, RoundOutcome.MADE, taken=(182, 0), belote=(20, 0)))
        # 182 is what some sources credit a sweep; the cap keeps it at 162.
        assert side_round(round_, NS).played.precision == 162 + 20 - 80

    def test_only_the_sides_own_belote_counts(self, build):
        round_ = one_round(build, build.contract_round(
            1, build.N, 90, Suit.SPADES, RoundOutcome.MADE, taken=(100, 62), belote=(0, 20)))
        assert side_round(round_, NS).played.precision == 10

    def test_a_failed_contract_has_a_negative_precision(self, build):
        round_ = one_round(build, build.contract_round(
            1, build.E, 110, Suit.CLUBS, RoundOutcome.FAILED, taken=(90, 72)))
        played = side_round(round_, EW).played
        assert played.failed and not played.made and played.precision == -38
        assert side_round(round_, NS).defended_set

    def test_a_slam_has_no_value_and_no_precision(self, build):
        round_ = one_round(build, build.contract_round(
            1, build.N, SlamLevel.SLAM, Suit.SPADES, RoundOutcome.MADE, taken=(162, 0)))
        played = side_round(round_, NS).played
        assert played.height == SLAM_BIN and played.value is None and played.precision is None

    def test_a_held_contract_is_played_but_neither_made_nor_failed(self, build):
        round_ = one_round(build, build.contract_round(
            1, build.N, 80, Suit.SPADES, RoundOutcome.HELD, taken=(81, 81)))
        ours, theirs = side_round(round_, NS), side_round(round_, EW)
        assert ours.played is not None
        assert not ours.played.made and not ours.played.failed
        assert theirs.defended and not theirs.defended_set

    def test_trumps_are_counted_in_the_declarers_dealt_hand(self, build):
        # The default deal gives North every spade and no heart.
        spades = one_round(build, build.contract_round(
            1, build.N, 80, Suit.SPADES, RoundOutcome.MADE, taken=(162, 0)))
        hearts = one_round(build, build.contract_round(
            1, build.N, 80, Suit.HEARTS, RoundOutcome.FAILED, taken=(0, 162)))
        assert side_round(spades, NS).played.trumps == 8
        assert side_round(hearts, NS).played.trumps == 0

    def test_a_mixed_hand_counts_only_the_trump_suit(self, build):
        hands = {
            build.N: tuple(Card(Suit.SPADES, r) for r in list(Rank)[:5])
            + tuple(Card(Suit.HEARTS, r) for r in list(Rank)[:3]),
            build.W: tuple(Card(Suit.HEARTS, r) for r in list(Rank)[3:])
            + tuple(Card(Suit.SPADES, r) for r in list(Rank)[5:]),
            build.S: tuple(Card(Suit.DIAMONDS, r) for r in Rank),
            build.E: tuple(Card(Suit.CLUBS, r) for r in Rank),
        }
        round_ = one_round(build, build.contract_round(
            1, build.N, 80, Suit.SPADES, RoundOutcome.MADE, taken=(100, 62), hands=hands))
        assert side_round(round_, NS).played.trumps == 5

    @pytest.mark.parametrize("trump", [TrumpVariant.NO_TRUMP, TrumpVariant.ALL_TRUMP])
    def test_a_suitless_contract_counts_no_trumps(self, build, trump):
        round_ = one_round(build, build.contract_round(
            1, build.N, 90, trump, RoundOutcome.MADE, taken=(100, 62)))
        assert side_round(round_, NS).played.trumps is None

    @pytest.mark.parametrize("multiplier", [2, 4])
    def test_a_double_is_taken_by_the_declarers_side_and_given_by_the_other(
        self, build, multiplier
    ):
        round_ = one_round(build, build.contract_round(
            1, build.N, 80, Suit.SPADES, RoundOutcome.FAILED, taken=(60, 102),
            multiplier=multiplier))
        assert side_round(round_, NS).played.doubled
        assert side_round(round_, EW).double_given
        assert not side_round(round_, NS).double_given

    def test_an_undoubled_contract_is_neither_given_nor_taken(self, build):
        round_ = one_round(build, build.contract_round(
            1, build.N, 80, Suit.SPADES, RoundOutcome.MADE, taken=(100, 62)))
        assert not side_round(round_, NS).played.doubled
        assert not side_round(round_, EW).double_given


class TestOpening:
    def test_the_side_that_bid_first_opened(self, build):
        # North opens 80, West bids 90 over it, South passes, East raises
        # its partner to 100 and plays it.
        round_ = one_round(build, build.contract_round(
            1, build.E, 100, Suit.HEARTS, RoundOutcome.MADE, taken=(50, 112),
            auction=[(build.N, 80), (build.W, 90), (build.S, None)]))
        ours, theirs = side_round(round_, NS), side_round(round_, EW)
        assert ours.opening.opened and ours.opening.level == "80"
        assert not ours.opening.kept and ours.opening.final is None
        assert not theirs.opening.opened and theirs.opening.level == "90"
        assert theirs.opening.position is build.W
        assert theirs.opening.kept and theirs.opening.final == "100" and theirs.opening.made

    def test_a_kept_but_failed_contract_is_not_made(self, build):
        round_ = one_round(build, build.contract_round(
            1, build.N, 120, Suit.SPADES, RoundOutcome.FAILED, taken=(70, 92)))
        opening = side_round(round_, NS).opening
        assert opening.kept and opening.level == "120+" and not opening.made

    def test_a_side_that_never_bid_has_no_opening(self, build):
        round_ = one_round(build, build.contract_round(
            1, build.N, 80, Suit.SPADES, RoundOutcome.MADE, taken=(100, 62)))
        assert side_round(round_, EW).opening is None


class TestRounds:
    def test_a_passed_round_is_a_deal_with_nothing_played(self, build):
        round_ = one_round(build, build.passed_round(1))
        facts = side_round(round_, NS)
        assert facts.played is None and facts.opening is None and not facts.defended

    def test_an_unscored_round_yields_nothing(self, build):
        round_ = one_round(build, build.unscored_round(1))
        assert side_round(round_, NS) is None

    def test_margin_is_marked_points_against_the_opponents(self, build):
        round_ = one_round(build, build.contract_round(
            1, build.N, 80, Suit.SPADES, RoundOutcome.MADE, taken=(100, 62), marked=(180, 60)))
        assert side_round(round_, NS).margin == 120
        assert side_round(round_, EW).margin == -120

    def test_side_rounds_skips_unscored_rounds_and_keeps_order(self, build):
        record = build.record(build.game([
            build.passed_round(1),
            build.unscored_round(2),
            build.contract_round(3, build.N, 80, Suit.SPADES, RoundOutcome.MADE, taken=(100, 62)),
        ]))
        assert [r.number for r in side_rounds(record, NS)] == [1, 3]


class TestGameLine:
    def test_tallies_both_sides_contracts_and_doubles(self, build):
        record = build.record(build.game([
            build.passed_round(1),
            build.contract_round(2, build.N, 80, Suit.SPADES, RoundOutcome.MADE, taken=(100, 62)),
            build.contract_round(3, build.S, 90, Suit.SPADES, RoundOutcome.FAILED,
                                 taken=(50, 112), multiplier=2),
            build.contract_round(4, build.E, 100, Suit.CLUBS, RoundOutcome.FAILED,
                                 taken=(90, 72), multiplier=2),
            build.contract_round(5, build.W, 80, Suit.HEARTS, RoundOutcome.MADE, taken=(40, 122)),
            build.contract_round(6, build.N, 80, Suit.SPADES, RoundOutcome.HELD, taken=(81, 81)),
        ]))
        assert game_line(side_rounds(record, NS)) == GameLine(
            deals=6, taken=3, made=1, failed=1, opponents=2, opponents_set=1,
            doubles_given=1, doubles_taken=1,
        )

    def test_as_dict_lists_every_field_in_order(self):
        line = GameLine(deals=3, taken=1)
        assert tuple(line.as_dict()) == GAME_LINE_FIELDS
        assert line.as_dict()["deals"] == 3


def test_precisions_lists_numeric_contracts_only(build):
    record = build.record(build.game([
        build.contract_round(1, build.N, 80, Suit.SPADES, RoundOutcome.MADE, taken=(100, 62)),
        build.contract_round(2, build.N, SlamLevel.SLAM, Suit.SPADES, RoundOutcome.MADE,
                             taken=(162, 0)),
        build.contract_round(3, build.E, 80, Suit.CLUBS, RoundOutcome.MADE, taken=(62, 100)),
    ]))
    assert precisions(side_rounds(record, NS)) == [20]

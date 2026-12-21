"""The duo report, the corpus reference and its cache, and the shared figures."""

import json
from datetime import UTC, datetime

import pytest
from contrai_core import Position, SlamLevel, Suit, TeamSide

from contrai_data import RoundOutcome, build_catalog
from contrai_stats.aggregate import (
    INTERVENED,
    OPENED,
    PAIR,
    STATS_VERSION,
    BoxStats,
    CacheStatus,
    CorpusReference,
    GameStats,
    Tally,
    box_stats,
    cache_path,
    cached_corpus_reference,
    corpus_reference,
    duo_report,
    expand,
    line_mean,
    precision_bucket,
    rate,
    rolling,
    shares,
)
from contrai_stats.facts import GameLine, Opening, Played
from contrai_stats.selection import Catalog

N, W, S, E = Position.NORTH, Position.WEST, Position.SOUTH, Position.EAST
SEATS = {N: ("a", "Ann"), S: ("b", "Bob"), W: ("c", "Cy"), E: ("d", "Di")}


def played(height="80", value=80, made=True, failed=False, precision=20, trumps=5):
    return Played(declarer=N, height=height, value=value, made=made, failed=failed,
                  precision=precision, trumps=trumps, doubled=False)


class TestTally:
    def test_an_opening_counts_its_level_kind_and_path(self):
        tally = Tally()
        tally.add_opening(Opening(N, "80", opened=True, kept=True, final="100", made=True))
        tally.add_opening(Opening(N, "90", opened=False, kept=False, final=None, made=False))
        assert tally.openings == 2
        assert tally.opening_kept == {"80": 1}
        assert tally.opened_n == {OPENED: 1, INTERVENED: 1}
        assert tally.opened_kept == {OPENED: 1} and tally.opened_made == {OPENED: 1}
        assert tally.path_n == {"80>100": 1} and tally.path_made == {"80>100": 1}

    def test_a_contract_counts_height_outcome_precision_trumps_and_value(self):
        tally = Tally()
        tally.add_played(played(precision=23, trumps=7))
        tally.add_played(played(made=False, failed=True, precision=-15, trumps=None))
        tally.add_played(played(height="slam", value=None, precision=None, trumps=3))
        assert tally.played == 3 and tally.made == 2 and tally.failed == 1
        assert tally.height_n == {"80": 2, "slam": 1}
        assert tally.precision_sum == {"80": 8} and tally.precision_n == {"80": 2}
        assert tally.precision_hist == {"20": 1, "-20": 1}
        assert tally.precision_mean == 4
        # Seven trumps land in the capped bar; the mean stays exact.
        assert tally.trumps == {"6": 1, "3": 1} and tally.trumps_sum == 10
        assert tally.trumps_n == 2
        assert tally.value_sum == 160 and tally.value_n == 2

    def test_an_empty_tally_has_no_precision_mean(self):
        assert Tally().precision_mean is None

    def test_round_trips_through_json(self):
        tally = Tally()
        tally.add_played(played())
        tally.add_opening(Opening(N, "80", opened=True, kept=True, final="80", made=True))
        again = Tally.from_json(json.loads(json.dumps(tally.to_json())))
        assert again == tally


@pytest.mark.parametrize(
    ("value", "bucket"), [(0, 0), (9, 0), (10, 10), (-1, -10), (-10, -10), (-250, -100), (130, 100)]
)
def test_precision_bucket(value, bucket):
    assert precision_bucket(value) == bucket


def write_corpus(build, root):
    """Four games, Ann and Bob together: two won or lost, one unreadable, one unfinished."""

    rounds = [
        build.passed_round(1),
        # Ann opens 80 and makes it, belote included.
        build.contract_round(2, N, 80, Suit.SPADES, RoundOutcome.MADE,
                             taken=(110, 52), belote=(20, 0), marked=(210, 52)),
        # Bob plays 100 doubled and fails.
        build.contract_round(3, S, 100, Suit.DIAMONDS, RoundOutcome.FAILED,
                             taken=(70, 92), marked=(0, 262), multiplier=2),
        # Di plays 90 and fails: a contract the duo sets.
        build.contract_round(4, E, 90, Suit.CLUBS, RoundOutcome.FAILED,
                             taken=(100, 62), marked=(252, 0)),
    ]
    build.write(root, build.game(
        rounds, game_id="g1", created_at="2026-09-01T10:00:00Z", seats=SEATS,
        winner=TeamSide.NS, totals=(2000, 1200)))
    build.write(root, build.game(
        [build.contract_round(1, W, SlamLevel.SLAM, Suit.HEARTS, RoundOutcome.MADE,
                              taken=(0, 162), marked=(0, 500)),
         # Ann's Slam: a contract with no precision to measure.
         build.contract_round(2, N, SlamLevel.SLAM, Suit.SPADES, RoundOutcome.MADE,
                              taken=(162, 0), marked=(500, 0))],
        game_id="g2", created_at="2026-09-02T10:00:00Z", seats=SEATS, winner=TeamSide.EW,
        totals=(900, 2100)))
    build.write(root, build.game(
        [], game_id="g3", created_at="2026-09-03T10:00:00Z", seats=SEATS))
    build.write(root, build.game(
        [build.passed_round(1)], game_id="g4", created_at="2026-09-04T10:00:00Z",
        seats=SEATS))
    build_catalog(root, now=datetime(2026, 12, 20, 12, 0, tzinfo=UTC))
    # Torn after the catalog was built: listed, no longer readable.
    (root / "games" / "g3.jsonl").write_text("{not json\n", encoding="utf-8")


@pytest.fixture
def catalog(tmp_path, build):
    root = tmp_path / "records"
    write_corpus(build, root)
    with Catalog(root) as opened:
        yield opened


class TestDuoReport:
    def test_one_entry_per_readable_game_oldest_first(self, catalog):
        report = duo_report(catalog, catalog.resolve("a"), catalog.resolve("b"))
        assert [g.game_id for g in report.games] == ["g1", "g2", "g4"]
        assert report.skipped == ("g3",)
        assert report.deals == 7

    def test_a_game_carries_result_margins_and_line(self, catalog):
        g1, g2, g4 = duo_report(catalog, catalog.resolve("a"), catalog.resolve("b")).games
        assert (g1.result, g1.final_margin) == ("won", 800)
        assert (g2.result, g2.final_margin) == ("lost", -1200)
        assert (g4.result, g4.final_margin) == (None, None)
        assert g1.round_margin == (210 - 52) + (0 - 262) + 252
        assert g1.line == GameLine(deals=4, taken=2, made=1, failed=1, opponents=1,
                                   opponents_set=1, doubles_given=0, doubles_taken=1)

    def test_contracts_are_credited_to_their_declarer(self, catalog):
        g1, g2, _ = duo_report(catalog, catalog.resolve("a"), catalog.resolve("b")).games
        assert g1.taken_by == {"a": 1, "b": 1}
        assert g1.made_by == {"a": 1, "b": 0}
        assert g1.precision_sum_by == {"a": 110 + 20 - 80, "b": 70 - 100}
        assert g1.precision_n_by == {"a": 1, "b": 1}
        # The Slam counts as taken and made, but has no precision.
        assert g2.taken_by == {"a": 1} and g2.made_by == {"a": 1}
        assert g2.precision_n_by == {}

    def test_tallies_split_by_player_and_sum_for_the_pair(self, catalog):
        tallies = duo_report(catalog, catalog.resolve("a"), catalog.resolve("b")).tallies
        assert tallies["a"].played == 2 and tallies["b"].played == 1
        assert tallies[PAIR].played == 3
        assert tallies["a"].opening_n == {"80": 1, "120+": 1}
        assert tallies["b"].opening_n == {"100": 1}
        assert tallies[PAIR].openings == 3

    def test_finished_filters_by_result(self, catalog):
        report = duo_report(catalog, catalog.resolve("a"), catalog.resolve("b"))
        assert [g.game_id for g in report.finished("won")] == ["g1"]
        assert [g.game_id for g in report.finished("lost")] == ["g2"]


class TestCorpusReference:
    def test_counts_both_sides_of_every_readable_game(self, catalog):
        progress = []
        reference = corpus_reference(catalog, lambda done, total: progress.append((done, total)))
        assert (reference.games, reference.skipped) == (3, 1)
        assert reference.built_at == "2026-12-20T12:00:00Z"
        assert reference.version == STATS_VERSION
        # Five contracts over both sides: Ann's two, Bob's, Di's, Cy's Slam.
        assert reference.tally.played == 5
        # The unfinished g4 counts for its rounds, not for a result.
        assert reference.results == {"won": 2, "lost": 2}
        assert reference.taken_hist["won"] == {"2": 1, "1": 1}
        assert progress == [(4, 4)]

    def test_per_game_means_a_line_field_over_one_result(self, catalog):
        reference = corpus_reference(catalog)
        # Won: NS of g1 (4 deals) and EW of g2 (2 deals).
        assert reference.per_game("won", "deals") == 3
        assert CorpusReference(built_at="x", version=1).per_game("won", "deals") is None

    def test_round_trips_through_json(self, catalog):
        reference = corpus_reference(catalog)
        again = CorpusReference.from_json(json.loads(json.dumps(reference.to_json())))
        assert again == reference


class TestCache:
    def test_a_miss_computes_and_writes_then_a_hit_reads_back(self, catalog):
        first, status = cached_corpus_reference(catalog)
        assert status is CacheStatus.REBUILT
        assert cache_path(catalog.root).is_file()
        second, status = cached_corpus_reference(catalog)
        assert status is CacheStatus.HIT and second == first

    @pytest.mark.parametrize(
        "change", [{"built_at": "2020-01-01T00:00:00Z"}, {"version": STATS_VERSION + 1}]
    )
    def test_another_build_or_version_is_recomputed(self, catalog, change):
        cached_corpus_reference(catalog)
        path = cache_path(catalog.root)
        data = json.loads(path.read_text(encoding="utf-8"))
        data.update(change, games=999)
        path.write_text(json.dumps(data), encoding="utf-8")
        reference, status = cached_corpus_reference(catalog)
        assert status is CacheStatus.REBUILT and reference.games == 3

    @pytest.mark.parametrize("content", ["{torn", "[]", '{"built_at": 1}'])
    def test_an_unreadable_cache_is_recomputed(self, catalog, content):
        cache_path(catalog.root).write_text(content, encoding="utf-8")
        _, status = cached_corpus_reference(catalog)
        assert status is CacheStatus.REBUILT

    def test_a_cache_of_the_wrong_shape_is_recomputed(self, catalog):
        cached_corpus_reference(catalog)
        path = cache_path(catalog.root)
        data = json.loads(path.read_text(encoding="utf-8"))
        del data["tally"]
        path.write_text(json.dumps(data), encoding="utf-8")
        _, status = cached_corpus_reference(catalog)
        assert status is CacheStatus.REBUILT

    def test_an_unwritable_cache_still_returns_the_figures(self, catalog):
        # A directory where the file should go: the write fails, cleanly.
        cache_path(catalog.root).with_suffix(".tmp").mkdir()
        reference, status = cached_corpus_reference(catalog)
        assert status is CacheStatus.UNWRITABLE and reference.games == 3


class TestFigures:
    def test_rate_needs_enough_cases(self):
        assert rate(5, 10) == 50
        assert rate(5, 9) is None
        assert rate(0, 0, min_cases=0) is None

    def test_shares_report_the_asked_keys_over_the_whole_total(self):
        assert shares({"a": 1, "b": 1, "other": 2}, ["a", "b"]) == [25, 25]
        assert shares({}, ["a"]) == [0.0]

    def test_rolling_weights_games_by_their_cases(self):
        games = [
            GameStats(game_id=str(i), created_at="", result=None, final_margin=None,
                      line=GameLine(taken=t, made=m), round_margin=0, taken_by={},
                      made_by={}, precision_sum_by={}, precision_n_by={})
            for i, (t, m) in enumerate([(1, 1), (3, 0), (0, 0), (0, 0)])
        ]
        values = rolling(games, lambda g: g.line.made, lambda g: g.line.taken, window=2)
        assert values == [None, 0.25, 0.0, None]

    def test_box_stats(self):
        stats = box_stats(range(1, 11))
        assert stats == BoxStats(p10=1.9, q1=3.25, median=5.5, q3=7.75, p90=9.1, mean=5.5)

    def test_box_stats_refuses_an_empty_sample(self):
        with pytest.raises(ValueError):
            box_stats([])

    def test_expand_rebuilds_the_sample_in_numeric_order(self):
        assert expand({"10": 1, "2": 2}) == [2, 2, 10]

    def test_line_mean(self):
        games = [
            GameStats(game_id="x", created_at="", result=None, final_margin=None,
                      line=GameLine(deals=d), round_margin=0, taken_by={}, made_by={},
                      precision_sum_by={}, precision_n_by={})
            for d in (8, 10)
        ]
        assert line_mean(games, "deals") == 9
        assert line_mean([], "deals") is None

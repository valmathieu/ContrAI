"""The plates: their pure helpers, and a smoke render of both in both languages.

Pure drawing is not unit-tested — whether a bar sits where it should is
checked by looking at the plate, as the engine's Rich rendering is checked
by running it. What is tested here is every helper with a branch, and
that both plates render end to end, in both languages, on a full report
and on the thin ones a real duo can produce: fewer games than the window,
no lost game, a single game.
"""

from datetime import UTC, datetime

import matplotlib.image
import pytest
from contrai_core import Position, SlamLevel, Suit, TeamSide, TrumpVariant

from contrai_data import RoundOutcome, build_catalog
from contrai_stats.aggregate import corpus_reference, duo_report
from contrai_stats.labels import LANGS
from contrai_stats.plates import draw_duo, plate_paths
from contrai_stats.plates.style import slug, spread
from contrai_stats.selection import Catalog

N, W, S, E = Position.NORTH, Position.WEST, Position.SOUTH, Position.EAST
SEATS = {N: ("a", "Ann"), S: ("b", "Bob"), W: ("c", "Cy"), E: ("d", "Di")}


class TestSpread:
    def test_labels_far_apart_stay_on_their_value(self):
        assert spread([0, 10, 20], gap=1) == [0, 10, 20]

    def test_colliding_labels_stack_around_their_mean(self):
        assert spread([5, 5.2], gap=1) == pytest.approx([4.6, 5.6])

    def test_clusters_keep_merging_until_none_overlap(self):
        heights = spread([0, 0.5, 1.4], gap=1)
        # The first two merge, then the third joins them: one cluster of three
        # stacked around 0.633.
        assert heights == pytest.approx([-0.3667, 0.6333, 1.6333], abs=1e-3)
        assert all(b - a >= 1 - 1e-9 for a, b in zip(heights, heights[1:]))

    def test_no_labels(self):
        assert spread([], gap=1) == []


class TestSlug:
    @pytest.mark.parametrize(
        ("name", "expected"),
        [("HichemR", "hichemr"), ("Élodie B.", "elodie-b"), ("  a__b  ", "a-b")],
    )
    def test_folds_to_lowercase_ascii(self, name, expected):
        assert slug(name, "id") == expected

    def test_falls_back_on_the_id(self):
        assert slug("李雷", "Player 42") == "player-42"

    def test_falls_back_on_a_constant_last(self):
        assert slug("李雷", "韩梅梅") == "player"


def contract(number, declarer, value, outcome, ns, *, suit=Suit.SPADES, multiplier=1,
             auction=None, build):
    """A contract round where NS takes ``ns`` card points."""

    return build.contract_round(number, declarer, value, suit, outcome, taken=(ns, 162 - ns),
                                marked=(ns, 162 - ns), multiplier=multiplier, auction=auction)


def game_rounds(build, seed):
    """A varied game: numeric and Slam contracts both ways, doubles, a pass."""

    made, failed = RoundOutcome.MADE, RoundOutcome.FAILED
    return [
        build.passed_round(1),
        contract(2, N, 80 + 10 * (seed % 5), made, 110, auction=[(N, 80), (W, 90)], build=build),
        contract(3, S, 100, failed, 70, suit=Suit.DIAMONDS, multiplier=2, build=build),
        contract(4, E, 90, failed if seed % 2 else made, 100 if seed % 2 else 60,
                 suit=Suit.CLUBS, build=build),
        contract(5, N, SlamLevel.SLAM, made, 162, build=build),
        contract(6, S, 140 + 10 * (seed % 3), made, 150, suit=TrumpVariant.NO_TRUMP, build=build),
        contract(7, W, 120, made, 30, suit=Suit.HEARTS, multiplier=4, build=build),
    ]


def make_root(tmp_path, build, results):
    """A catalogued root where Ann and Bob play one game per result, in order."""

    root = tmp_path / "records"
    for index, result in enumerate(results):
        winner = {"won": TeamSide.NS, "lost": TeamSide.EW, None: None}[result]
        totals = {"won": (2000, 1500), "lost": (1400, 2050), None: None}[result]
        month = 9 + index * 4 // max(len(results), 1)
        build.write(root, build.game(
            game_rounds(build, index), game_id=f"g{index:03d}",
            created_at=f"2026-{month:02d}-{1 + index % 27:02d}T10:00:00Z", seats=SEATS,
            winner=winner, totals=totals))
    build_catalog(root, now=datetime(2026, 12, 20, 12, 0, tzinfo=UTC))
    return root


def render(root, out, **options):
    with Catalog(root) as catalog:
        report = duo_report(catalog, catalog.resolve("a"), catalog.resolve("b"))
        reference = corpus_reference(catalog)
    return report, draw_duo(report, reference, out, **options)


def assert_png(path):
    image = matplotlib.image.imread(path)
    assert image.shape[0] > 1000 and image.shape[1] > 1000


class TestDrawDuo:
    @pytest.mark.parametrize("lang", LANGS)
    def test_both_plates_render_on_a_full_report(self, tmp_path, build, lang):
        root = make_root(tmp_path, build, ["won", "lost"] * 15 + [None])
        report, paths = render(root, tmp_path / "out", lang=lang, window=10)
        assert paths == plate_paths(report, tmp_path / "out")
        for path in paths:
            assert_png(path)

    def test_fewer_games_than_the_window_and_no_lost_game(self, tmp_path, build):
        root = make_root(tmp_path, build, ["won", "won", None])
        _, paths = render(root, tmp_path / "out", window=20)
        for path in paths:
            assert_png(path)

    def test_a_single_unfinished_game(self, tmp_path, build):
        root = make_root(tmp_path, build, [None])
        _, paths = render(root, tmp_path / "out", lang="fr", window=1)
        for path in paths:
            assert_png(path)

    def test_a_report_without_games_is_refused(self, tmp_path, build):
        root = make_root(tmp_path, build, ["won"])
        with Catalog(root) as catalog:
            report = duo_report(catalog, catalog.resolve("a"), catalog.resolve("c"))
            reference = corpus_reference(catalog)
        with pytest.raises(ValueError, match="no game"):
            draw_duo(report, reference, tmp_path / "out")

    def test_plate_paths_are_language_free_and_named_after_the_players(self, tmp_path, build):
        root = make_root(tmp_path, build, ["won"])
        with Catalog(root) as catalog:
            report = duo_report(catalog, catalog.resolve("a"), catalog.resolve("b"))
        profile, performance = plate_paths(report, tmp_path)
        assert profile.name == "duo-ann-bob-1-profile.png"
        assert performance.name == "duo-ann-bob-2-performance.png"

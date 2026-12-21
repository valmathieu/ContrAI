"""Selecting games from a records root's catalog."""

import sqlite3
from datetime import UTC, datetime

import pytest
from contrai_core import Position, Suit, TeamSide

from contrai_data import CatalogError, RoundOutcome, build_catalog, catalog_path
from contrai_stats.selection import Catalog, Player, PlayerLookupError

N, W, S, E = Position.NORTH, Position.WEST, Position.SOUTH, Position.EAST


def seats(**names):
    """Seat to (id, name); ``n="a:Ann"`` seats player ``a`` called Ann North."""

    keys = {"n": N, "w": W, "s": S, "e": E}
    return {keys[k]: tuple(v.split(":")) for k, v in names.items()}


@pytest.fixture
def root(tmp_path, build):
    """Four games: Ann and Bob share a side in the first three."""

    root = tmp_path / "records"
    contract = build.contract_round(1, N, 80, Suit.SPADES, RoundOutcome.MADE, taken=(100, 62))
    games = [
        # Together North-South, won; Ann still called "Ann".
        ("g2", "2026-09-02T10:00:00Z", seats(n="a:Ann", s="b:Bob", w="c:Cy", e="d:Di"),
         TeamSide.NS, (2000, 1500)),
        # Together East-West, lost — and earlier than g2.
        ("g1", "2026-09-01T10:00:00Z", seats(w="a:Ann", e="b:Bob", n="c:Cy", s="d:Di"),
         TeamSide.NS, (2100, 900)),
        # Together, Ann renamed, the game unfinished.
        ("g3", "2026-09-03T10:00:00Z", seats(s="a:Annie", n="b:Bob", w="c:Cy", e="d:Di"),
         None, None),
        # Opponents: Ann North, Bob West.
        ("g4", "2026-09-04T10:00:00Z", seats(n="a:Annie", w="b:Bob", s="c:Cy", e="x:Cy"),
         TeamSide.EW, (1200, 2010)),
    ]
    for game_id, created_at, seated, winner, totals in games:
        build.write(root, build.game(
            [contract], game_id=game_id, created_at=created_at, seats=seated,
            winner=winner, totals=totals,
        ))
    build_catalog(root, now=datetime(2026, 12, 20, 12, 0, tzinfo=UTC))
    return root


class TestOpening:
    def test_reads_the_build_stamp(self, root):
        with Catalog(root) as catalog:
            assert catalog.built_at == "2026-12-20T12:00:00Z"

    def test_a_root_without_catalog_is_refused_and_left_untouched(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            Catalog(tmp_path)
        assert not catalog_path(tmp_path).exists()

    def test_another_schema_version_asks_for_a_rebuild(self, root):
        connection = sqlite3.connect(catalog_path(root))
        connection.execute("PRAGMA user_version = 999")
        connection.close()
        with pytest.raises(CatalogError, match="rebuild it"):
            Catalog(root)

    def test_a_file_that_is_no_database_is_refused(self, tmp_path):
        catalog_path(tmp_path).write_bytes(b"not a database at all" * 100)
        with pytest.raises(CatalogError, match="not a catalog"):
            Catalog(tmp_path)


class TestResolve:
    def test_by_id_with_the_most_recent_name(self, root):
        with Catalog(root) as catalog:
            assert catalog.resolve("a") == Player(id="a", name="Annie")

    def test_by_display_name(self, root):
        with Catalog(root) as catalog:
            assert catalog.resolve("Bob") == Player(id="b", name="Bob")

    def test_by_a_past_display_name(self, root):
        with Catalog(root) as catalog:
            assert catalog.resolve("Ann").id == "a"

    def test_an_unknown_player_is_refused(self, root):
        with Catalog(root) as catalog, pytest.raises(PlayerLookupError) as caught:
            catalog.resolve("nobody")
        assert caught.value.candidates == ()
        assert "nobody" in str(caught.value)

    def test_a_name_several_ids_carried_lists_them(self, root):
        with Catalog(root) as catalog, pytest.raises(PlayerLookupError) as caught:
            catalog.resolve("Cy")
        assert caught.value.candidates == ("c", "x")
        assert "c, x" in str(caught.value)


class TestGames:
    def test_duo_games_are_those_on_one_side_oldest_first(self, root):
        with Catalog(root) as catalog:
            duo = catalog.duo_games(catalog.resolve("a"), catalog.resolve("b"))
        assert [d.game.game_id for d in duo] == ["g1", "g2", "g3"]
        assert [d.side for d in duo] == [TeamSide.EW, TeamSide.NS, TeamSide.NS]
        assert duo[0].seats == {W: "a", E: "b"}
        assert duo[2].seats == {S: "a", N: "b"}

    def test_a_duo_game_carries_results_totals_and_path(self, root):
        with Catalog(root) as catalog:
            g1, g2, g3 = (d.game for d in catalog.duo_games(Player("a", ""), Player("b", "")))
        assert g1.results == {TeamSide.NS: "won", TeamSide.EW: "lost"}
        assert g2.totals == {TeamSide.NS: 2000, TeamSide.EW: 1500}
        assert g3.results == {TeamSide.NS: None, TeamSide.EW: None} and g3.totals is None
        assert g2.path == root / "games" / "g2.jsonl" and g2.path.is_file()
        assert g1.created_at == "2026-09-01T10:00:00Z"

    def test_players_who_never_shared_a_side_have_no_duo_games(self, root):
        with Catalog(root) as catalog:
            assert catalog.duo_games(Player("a", ""), Player("d", "")) == ()

    def test_games_lists_the_whole_catalog_oldest_first(self, root):
        with Catalog(root) as catalog:
            assert [g.game_id for g in catalog.games()] == ["g1", "g2", "g3", "g4"]

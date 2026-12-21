"""``contrai-stats duo``: arguments, every refusal, and an end-to-end run."""

import sqlite3
from datetime import UTC, datetime
from pathlib import Path

import pytest
from contrai_core import Position, Suit, TeamSide

from contrai_data import RoundOutcome, build_catalog, catalog_path
from contrai_stats import cli
from contrai_stats.aggregate import cache_path

N, W, S, E = Position.NORTH, Position.WEST, Position.SOUTH, Position.EAST


def write_root(root, build, games=3, *, seats=None):
    """``games`` games where Ann (a) and Bob (b) sit North-South."""

    seats = seats or {N: ("a", "Ann"), S: ("b", "Bob"), W: ("c", "Cy"), E: ("d", "Di")}
    for index in range(games):
        build.write(root, build.game(
            [build.contract_round(1, N, 80, Suit.SPADES, RoundOutcome.MADE, taken=(100, 62),
                                  marked=(180, 62))],
            game_id=f"g{index}", created_at=f"2026-09-{index + 1:02d}T10:00:00Z", seats=seats,
            winner=TeamSide.NS if index % 2 else TeamSide.EW, totals=(2000, 1500)))
    build_catalog(root, now=datetime(2026, 12, 20, 12, 0, tzinfo=UTC))
    return root


@pytest.fixture
def root(tmp_path, build):
    return write_root(tmp_path / "records", build)


def run(capsys, *argv):
    code = cli.main(list(argv))
    out, err = capsys.readouterr()
    return code, out, err


class TestArguments:
    def test_defaults(self):
        args = cli.build_parser().parse_args(["duo", "a", "b"])
        assert (args.root, args.out, args.lang, args.window) == (None, None, "en", 20)

    def test_a_window_below_one_is_a_usage_error(self, capsys):
        with pytest.raises(SystemExit) as caught:
            cli.main(["duo", "a", "b", "--window", "0"])
        assert caught.value.code == 2
        assert "at least 1" in capsys.readouterr().err

    def test_an_unknown_language_is_a_usage_error(self):
        with pytest.raises(SystemExit) as caught:
            cli.main(["duo", "a", "b", "--lang", "de"])
        assert caught.value.code == 2

    def test_the_same_player_twice_is_a_usage_error(self, capsys):
        with pytest.raises(SystemExit) as caught:
            cli.main(["duo", "a", "a"])
        assert caught.value.code == 2
        assert "two different players" in capsys.readouterr().err

    def test_a_subcommand_is_required(self):
        with pytest.raises(SystemExit) as caught:
            cli.main([])
        assert caught.value.code == 2


class TestPaths:
    def test_the_default_root_and_out_sit_under_contrai_home(self, contrai_home):
        assert cli.resolve_root(None) == contrai_home / "records"
        assert cli.default_out() == contrai_home / "reports"

    def test_a_games_directory_stands_for_its_parent(self, tmp_path):
        assert cli.resolve_root(tmp_path / "corpus" / "games") == tmp_path / "corpus"
        assert cli.resolve_root(tmp_path / "corpus") == tmp_path / "corpus"


class TestRun:
    def test_draws_both_plates_and_prints_their_paths(self, capsys, root, tmp_path):
        code, out, err = run(capsys, "duo", "Ann", "b", "--root", str(root),
                             "--out", str(tmp_path / "plates"), "--lang", "fr", "--window", "2")
        assert code == 0
        paths = [Path(line) for line in out.splitlines()]
        assert [p.name for p in paths] == ["duo-ann-bob-1-profile.png",
                                           "duo-ann-bob-2-performance.png"]
        assert all(p.is_file() and p.parent == tmp_path / "plates" for p in paths)
        assert "Ann (a) + Bob (b): 3 games together" in err
        assert "reading the corpus: 3/3 games" in err
        assert cache_path(root).is_file()

    def test_a_second_run_reads_the_cache(self, capsys, root, tmp_path):
        run(capsys, "duo", "a", "b", "--root", str(root), "--out", str(tmp_path))
        code, _, err = run(capsys, "duo", "a", "b", "--root", str(root), "--out", str(tmp_path))
        assert code == 0 and "reading the corpus" not in err

    def test_plates_default_to_contrai_home(self, capsys, root, contrai_home):
        code, out, _ = run(capsys, "duo", "a", "b", "--root", str(root / "games"))
        assert code == 0
        assert all(Path(line).parent == contrai_home / "reports" for line in out.splitlines())

    def test_warns_when_there_are_fewer_games_than_the_window(self, capsys, root, tmp_path):
        _, _, err = run(capsys, "duo", "a", "b", "--root", str(root), "--out", str(tmp_path))
        assert "only 3 games: the rolling curves need 20" in err

    def test_reports_skipped_records(self, capsys, root, tmp_path):
        (root / "games" / "g0.jsonl").unlink()
        code, _, err = run(capsys, "duo", "a", "b", "--root", str(root), "--out", str(tmp_path))
        assert code == 0
        assert "1 games skipped" in err

    def test_warns_when_the_cache_cannot_be_written(self, capsys, root, tmp_path):
        cache_path(root).with_suffix(".tmp").mkdir()
        code, _, err = run(capsys, "duo", "a", "b", "--root", str(root), "--out", str(tmp_path))
        assert code == 0 and "could not be cached" in err


class TestRefusals:
    def test_no_catalog_points_at_contrai_catalog(self, capsys, tmp_path):
        code, _, err = run(capsys, "duo", "a", "b", "--root", str(tmp_path))
        assert code == 1
        assert "No catalog" in err and "contrai catalog" in err

    def test_a_stale_catalog_asks_for_a_rebuild(self, capsys, root):
        connection = sqlite3.connect(catalog_path(root))
        connection.execute("PRAGMA user_version = 999")
        connection.close()
        code, _, err = run(capsys, "duo", "a", "b", "--root", str(root))
        assert code == 1 and "rebuild it" in err

    def test_an_unknown_player(self, capsys, root):
        code, _, err = run(capsys, "duo", "a", "zed", "--root", str(root))
        assert code == 1 and "'zed'" in err

    def test_an_id_and_a_name_of_the_same_player(self, capsys, root):
        code, _, err = run(capsys, "duo", "a", "Ann", "--root", str(root))
        assert code == 1 and "same player (a)" in err

    def test_players_who_never_shared_a_side(self, capsys, root):
        code, _, err = run(capsys, "duo", "a", "c", "--root", str(root))
        assert code == 1 and "no game where Ann (a) and Cy (c) sit on the same side" in err

    def test_no_readable_game(self, capsys, root):
        for path in (root / "games").glob("*.jsonl"):
            path.unlink()
        code, _, err = run(capsys, "duo", "a", "b", "--root", str(root))
        assert code == 1
        assert "3 games skipped" in err and "none of their games could be read" in err

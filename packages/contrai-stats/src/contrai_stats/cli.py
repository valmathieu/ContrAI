"""``contrai-stats`` — reports drawn from a records corpus.

One subcommand so far::

    contrai-stats duo A B [--root ROOT] [--out DIR] [--lang en|fr] [--window N]

draws a duo's profile and performance plates against the corpus. ``A``
and ``B`` are player ids or display names, resolved in the catalog of
``ROOT`` (``$CONTRAI_HOME/records`` by default) — build it first with
``contrai catalog ROOT``. The plates are written to ``DIR``
(``$CONTRAI_HOME/reports`` by default), never into the corpus; the only
file this command writes beside the catalog is the corpus-figures cache.

Exit codes: 0 on success, 1 when the corpus cannot answer (no catalog,
unknown or ambiguous player, no game together, no readable record), 2 on
a usage error.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from contrai_data import CatalogError, records_root

from .aggregate import CacheStatus, cached_corpus_reference, duo_report
from .labels import LANGS
from .plates import draw_duo
from .selection import Catalog, PlayerLookupError


def _positive(text: str) -> int:
    """An argparse type: a strictly positive integer."""

    value = int(text)
    if value < 1:
        raise argparse.ArgumentTypeError(f"must be at least 1, got {value}")
    return value


def build_parser() -> argparse.ArgumentParser:
    """The command line's parser.

    Returns:
        The parser, with its ``duo`` subcommand.
    """

    parser = argparse.ArgumentParser(
        prog="contrai-stats",
        description="Reports drawn from a ContrAI records corpus.",
    )
    commands = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")
    duo = commands.add_parser(
        "duo",
        help="draw a duo's profile and performance plates against the corpus",
        description=(
            "Draw two plates on the games two players shared a side in — a profile "
            "(how they play) and a performance plate (what it earns) — each figure "
            "next to the same figure over the whole corpus. Needs the catalog "
            "`contrai catalog ROOT` builds."
        ),
    )
    duo.add_argument("first", metavar="A", help="a player id or display name")
    duo.add_argument("second", metavar="B", help="the other player's id or display name")
    duo.add_argument(
        "--root", type=Path, default=None,
        help="the records root (default: $CONTRAI_HOME/records); a games/ "
        "directory stands for its parent",
    )
    duo.add_argument(
        "--out", type=Path, default=None,
        help="where to write the plates (default: $CONTRAI_HOME/reports)",
    )
    duo.add_argument("--lang", choices=LANGS, default=LANGS[0],
                     help="the plates' language (default: en)")
    duo.add_argument("--window", type=_positive, default=20, metavar="N",
                     help="games per rolling mean (default: 20)")
    return parser


def resolve_root(path: Path | None) -> Path:
    """The records root a ``--root`` argument names.

    Args:
        path: The argument, or ``None`` when it was left out.

    Returns:
        ``$CONTRAI_HOME/records`` for no argument, the parent of a
        ``games`` directory, and the path itself otherwise.
    """

    if path is None:
        return records_root()
    return path.parent if path.name == "games" else path


def default_out() -> Path:
    """Where plates go when ``--out`` is left out.

    Returns:
        ``$CONTRAI_HOME/reports`` — beside the records root, never in it.
    """

    return records_root().parent / "reports"


def _progress(done: int, total: int) -> None:
    """Report the corpus pass on stderr, on one rewritten line."""

    end = "\n" if done == total else ""
    print(f"\r  reading the corpus: {done}/{total} games", end=end, file=sys.stderr, flush=True)


def _duo(args: argparse.Namespace, parser: argparse.ArgumentParser) -> int:
    """Run ``contrai-stats duo``."""

    if args.first == args.second:
        parser.error("A and B must be two different players")
    root = resolve_root(args.root)
    try:
        with Catalog(root) as catalog:
            first, second = catalog.resolve(args.first), catalog.resolve(args.second)
            if first.id == second.id:
                print(f"contrai-stats: {args.first!r} and {args.second!r} are the same player "
                      f"({first.id})", file=sys.stderr)
                return 1
            report = duo_report(catalog, first, second)
            if not report.games and not report.skipped:
                print(f"contrai-stats: no game where {first.name} ({first.id}) and "
                      f"{second.name} ({second.id}) sit on the same side", file=sys.stderr)
                return 1
            print(f"{first.name} ({first.id}) + {second.name} ({second.id}): "
                  f"{len(report.games)} games together", file=sys.stderr)
            if report.skipped:
                print(f"  {len(report.skipped)} games skipped: their record is missing or "
                      "unreadable", file=sys.stderr)
            if not report.games:
                print("contrai-stats: none of their games could be read", file=sys.stderr)
                return 1
            if len(report.games) < args.window:
                print(f"  only {len(report.games)} games: the rolling curves need "
                      f"{args.window} (see --window)", file=sys.stderr)
            reference, status = cached_corpus_reference(catalog, _progress)
    except FileNotFoundError as exc:
        print(f"contrai-stats: {exc} — run `contrai catalog {root}` first", file=sys.stderr)
        return 1
    except (CatalogError, PlayerLookupError) as exc:
        print(f"contrai-stats: {exc}", file=sys.stderr)
        return 1
    if status is CacheStatus.UNWRITABLE:
        print("  the corpus figures could not be cached; the next run reads the corpus again",
              file=sys.stderr)
    for path in draw_duo(report, reference, args.out or default_out(), lang=args.lang,
                         window=args.window):
        print(path)
    return 0


def main(argv: list[str] | None = None) -> int:
    """Run ``contrai-stats``.

    Args:
        argv: Argument strings, excluding the program name; ``None``
            reads ``sys.argv[1:]``.

    Returns:
        The exit code.
    """

    parser = build_parser()
    args = parser.parse_args(argv)
    # ``duo`` is the only subcommand, and argparse refuses any other.
    return _duo(args, parser)

"""The duo report's two plates, drawn from a report and the corpus figures.

:func:`draw_duo` is the whole surface: the CLI and any notebook call it,
and the panel-by-panel drawing stays private to :mod:`.profile` and
:mod:`.performance`.
"""

from __future__ import annotations

from pathlib import Path

from ..aggregate import CorpusReference, DuoReport
from ..labels import Labels
from .performance import draw_performance
from .profile import draw_profile
from .style import PlateContext, slug


def plate_paths(report: DuoReport, out: Path) -> tuple[Path, Path]:
    """Where a duo's two plates are written.

    Args:
        report: The duo's report.
        out: The output directory.

    Returns:
        ``duo-<first>-<second>-1-profile.png`` and
        ``…-2-performance.png`` under ``out``; names are language-free,
        so an English and a French run overwrite the same files.
    """

    stem = (
        f"duo-{slug(report.first.name, report.first.id)}"
        f"-{slug(report.second.name, report.second.id)}"
    )
    return out / f"{stem}-1-profile.png", out / f"{stem}-2-performance.png"


def draw_duo(
    report: DuoReport, reference: CorpusReference, out: Path, *, lang: str = "en", window: int = 20
) -> tuple[Path, Path]:
    """Draw a duo's profile and performance plates.

    Args:
        report: The duo's report; it must hold at least one game.
        reference: The corpus figures.
        out: The output directory, created if missing.
        lang: The plates' language, ``"en"`` or ``"fr"``.
        window: Games per rolling mean.

    Returns:
        The two PNG files written.

    Raises:
        ValueError: If the report holds no game, or the language is
            unknown.
    """

    if not report.games:
        raise ValueError("A duo report with no game has nothing to draw")
    ctx = PlateContext.build(report, reference, Labels(lang), window)
    profile, performance = plate_paths(report, out)
    draw_profile(ctx, profile)
    draw_performance(ctx, performance)
    return profile, performance


__all__ = ["draw_duo", "plate_paths"]

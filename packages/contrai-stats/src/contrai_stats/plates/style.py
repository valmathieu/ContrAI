"""The plates' shared look: palette, axes styling, captions, curves.

**Colour follows the entity**, on every panel of both plates: the first
player is blue, the second orange, the pair aqua, the corpus grey, each
with a pale variant for secondary marks. One y-axis per chart, never two.

**Figures, not pyplot.** Plates are built on :class:`~matplotlib.figure.Figure`
with an explicit Agg canvas and drawn inside :func:`matplotlib.rc_context`,
so rendering never touches pyplot's global state or the process's
backend: a report can be drawn from a CLI, a test or a notebook alike.
Fonts, sizes and colours are read when artists are created *and* when
the figure is drawn, so the context must cover both — :func:`plate`
does.
"""

from __future__ import annotations

import datetime as dt
import re
import textwrap
import unicodedata
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Final

import matplotlib
from matplotlib.axes import Axes
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.legend_handler import HandlerTuple
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle

from ..aggregate import PAIR, CorpusReference, DuoReport, Tally
from ..labels import Labels

BLUE, ORANGE, AQUA, GRAY = "#257de0", "#f47230", "#00b894", "#9a9a9a"
PALE_BLUE, PALE_ORANGE, PALE_AQUA, PALE_GRAY = "#9dc8f7", "#f9c6a8", "#99e3d4", "#d6d6d6"
INK, INK2, GRID, CAPTION_FILL = "#191919", "#666666", "#e5e5e5", "#f5f7fa"

#: The corpus reference lines' dash pattern.
DASHES: Final = (0, (4, 3))

#: Resolution the plates are saved at.
DPI: Final = 120

#: Matplotlib settings every plate is drawn under. Segoe UI where the
#: system has it, DejaVu Sans (shipped with matplotlib) everywhere else.
RC: Final = {
    "font.family": "sans-serif",
    "font.sans-serif": ["Segoe UI", "DejaVu Sans"],
    "font.size": 9.5,
    "axes.edgecolor": GRID,
    "axes.labelcolor": INK2,
    "xtick.color": INK2,
    "ytick.color": INK2,
}


@dataclass(frozen=True, slots=True)
class Entity:
    """Someone a figure is drawn for: a player, the pair, the corpus.

    Attributes:
        key: Stable key.
        label: The name printed for it.
        color: Its colour.
        pale: Its pale colour, for secondary marks.
        tally: Its openings and contracts.
        player_id: The player's id, for a player; ``None`` otherwise.
    """

    key: str
    label: str
    color: str
    pale: str
    tally: Tally
    player_id: str | None = None


@dataclass(frozen=True, slots=True)
class PlateContext:
    """What every panel of a duo's plates needs.

    Attributes:
        report: The duo's report.
        reference: The corpus figures.
        t: The texts, in the plate's language.
        window: Games per rolling mean.
        first: The first player.
        second: The second player.
        pair: The pair.
        corpus: The corpus.
        dates: Each game's start, oldest first.
    """

    report: DuoReport
    reference: CorpusReference
    t: Labels
    window: int
    first: Entity
    second: Entity
    pair: Entity
    corpus: Entity
    dates: tuple[dt.datetime, ...]

    @classmethod
    def build(
        cls, report: DuoReport, reference: CorpusReference, t: Labels, window: int
    ) -> PlateContext:
        """Assemble the context of a duo's plates.

        Args:
            report: The duo's report; it must hold at least one game.
            reference: The corpus figures.
            t: The texts.
            window: Games per rolling mean.

        Returns:
            The context.
        """

        first, second = report.first, report.second
        return cls(
            report=report,
            reference=reference,
            t=t,
            window=window,
            first=Entity("first", first.name, BLUE, PALE_BLUE, report.tallies[first.id], first.id),
            second=Entity(
                "second", second.name, ORANGE, PALE_ORANGE, report.tallies[second.id], second.id
            ),
            pair=Entity(PAIR, f"{first.name} + {second.name}", AQUA, PALE_AQUA, report.tallies[PAIR]),
            corpus=Entity("corpus", t("corpus"), GRAY, PALE_GRAY, reference.tally),
            dates=tuple(
                dt.datetime.fromisoformat(game.created_at.replace("Z", "+00:00"))
                for game in report.games
            ),
        )

    @property
    def players(self) -> tuple[Entity, Entity]:
        """The two players."""

        return self.first, self.second

    @property
    def trio(self) -> tuple[Entity, Entity, Entity]:
        """The two players, then the pair."""

        return self.first, self.second, self.pair

    def short(self, entity: Entity) -> str:
        """An entity's name in running text: "pair" for the pair.

        Args:
            entity: The entity.

        Returns:
            Its label, or the word for "pair".
        """

        return self.t("pair") if entity is self.pair else entity.label

    def series(
        self, figure: Callable[[Tally], Sequence[float | None]]
    ) -> list[tuple[Entity, Sequence[float | None]]]:
        """One bar series per player, one for the pair, then the corpus.

        Args:
            figure: The same computation, applied to each tally.

        Returns:
            ``(entity, values)`` pairs, corpus last.
        """

        return [(entity, figure(entity.tally)) for entity in (*self.trio, self.corpus)]

    def listing(self, figure: Callable[[Tally], float | None], fmt: Callable[[float], str]) -> str:
        """``"A 2.4, B 1.8, pair 4.2, corpus 4.6"`` for a subtitle.

        Args:
            figure: The figure, computed from a tally.
            fmt: How to format it.

        Returns:
            The comma-separated listing, corpus last.
        """

        return ", ".join(
            self.t("list_item", name=self.short(entity), value=self.t.maybe(figure(entity.tally), fmt))
            for entity in (*self.trio, self.corpus)
        )

    @property
    def period(self) -> str:
        """``"from <first game> to <last game>"``."""

        return self.t("period", start=self.t.date(self.dates[0]), end=self.t.date(self.dates[-1]))


@contextmanager
def plate(width: float, height: float, rows: int, cols: int) -> Iterator[tuple[Figure, list[list[Axes]]]]:
    """A blank plate, drawn under :data:`RC`.

    Args:
        width: Figure width, inches.
        height: Figure height, inches.
        rows: Panel rows.
        cols: Panel columns.

    Yields:
        The figure and its ``rows × cols`` axes. Save it inside the block.
    """

    with matplotlib.rc_context(RC):
        figure = Figure(figsize=(width, height))
        FigureCanvasAgg(figure)
        axes = figure.subplots(rows, cols, squeeze=False)
        yield figure, [list(row) for row in axes]


def save(figure: Figure, path: Path) -> None:
    """Write a plate as PNG.

    Args:
        figure: The plate.
        path: The file; its directory is created if missing.
    """

    path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(path, dpi=DPI, facecolor="white")


def style_axes(ax: Axes, title: str, subtitle: str, grid: str | None = "y") -> None:
    """Title, subtitle and recessive frame of a panel.

    Args:
        ax: The panel.
        title: Its title.
        subtitle: The grey line under the title; may be empty.
        grid: The grid's axis (``"x"``, ``"y"``) or ``None`` for none.
    """

    ax.set_title(title, loc="left", color=INK, fontsize=11.5, fontweight="bold", pad=20)
    subtitle_line(ax, subtitle)
    if grid:
        ax.grid(axis=grid, color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)


def subtitle_line(ax: Axes, text: str) -> None:
    """The grey line between a panel's title and its plot.

    Args:
        ax: The panel.
        text: The line.
    """

    ax.text(0, 1.025, text, transform=ax.transAxes, color=INK2, fontsize=8.8,
            backgroundcolor="white")


def caption(ax: Axes, text: str, width: int = 92) -> None:
    """The panel's how-to-read box, under its x axis.

    Args:
        ax: The panel.
        text: The caption.
        width: Characters per line.
    """

    ax.annotate(textwrap.fill(text, width), (0, 0), xycoords="axes fraction", xytext=(0, -46),
                textcoords="offset points", va="top", ha="left", fontsize=8.8, color=INK,
                bbox={"boxstyle": "round,pad=.5", "fc": CAPTION_FILL, "ec": "none"})


def swatch(color: str, edge: str | None = None) -> Rectangle:
    """A legend patch.

    Args:
        color: Its fill.
        edge: Its edge colour; none by default.

    Returns:
        The patch.
    """

    if edge is None:
        return Rectangle((0, 0), 1, 1, color=color)
    return Rectangle((0, 0), 1, 1, fc=color, ec=edge, lw=1.5)


def grouped(
    ax: Axes,
    categories: Sequence[str],
    series: Sequence[tuple[Entity, Sequence[float | None]]],
    fmt: Callable[[float], str] | None = None,
) -> None:
    """Bars per category, one per series, with a legend.

    Args:
        ax: The panel.
        categories: The x labels.
        series: ``(entity, one value per category)``; a ``None`` value
            leaves its slot empty.
        fmt: When given, each bar is labelled with its formatted value.
    """

    width = 0.8 / len(series)
    for index, (entity, values) in enumerate(series):
        for slot, value in enumerate(values):
            if value is None:
                continue
            x = slot - 0.4 + width * (index + 0.5)
            ax.bar(x, value, width * 0.92, color=entity.color)
            if fmt:
                ax.text(x, value, fmt(value), ha="center", va="bottom" if value >= 0 else "top",
                        fontsize=6.8, color=INK2)
    ax.set_xticks(range(len(categories)), categories)
    ax.legend([swatch(entity.color) for entity, _ in series], [entity.label for entity, _ in series],
              frameon=False, fontsize=8.5, loc="upper right")


def month_marks(ax: Axes, dates: Sequence[dt.datetime], t: Labels) -> None:
    """Thin separators between months on a game-number axis, named on top.

    Args:
        ax: The panel; game ``i`` (1-based) sits at x = ``i``.
        dates: Each game's start, oldest first.
        t: The texts, for month names.
    """

    start = 1
    for index in range(1, len(dates) + 1):
        boundary = index < len(dates) and dates[index].month != dates[index - 1].month
        if boundary:
            ax.axvline(index + 0.5, color=GRID, lw=1)
        if boundary or index == len(dates):
            # Too short a stretch leaves no room for its name.
            if index - start >= 6:
                ax.text((start + index) / 2, 1, t.month(dates[index - 1].month),
                        transform=ax.get_xaxis_transform(), ha="center", va="top",
                        color=INK2, fontsize=8.5)
            start = index + 1


def spread(values: Sequence[float], gap: float) -> list[float]:
    """Label heights for sorted values: each near its value, none closer than ``gap``.

    Labels that would collide are merged into a cluster stacked evenly
    around the cluster's mean value; clusters keep merging until none
    overlap. A lone label stays exactly at its value.

    Args:
        values: The values, in ascending order.
        gap: The smallest distance allowed between two labels.

    Returns:
        One height per value, in the same order.
    """

    clusters = [[value] for value in values]

    def heights(cluster: list[float]) -> list[float]:
        centre = sum(cluster) / len(cluster)
        return [centre + (i - (len(cluster) - 1) / 2) * gap for i in range(len(cluster))]

    merged = True
    while merged:
        merged = False
        for index in range(len(clusters) - 1):
            if heights(clusters[index])[-1] + gap > heights(clusters[index + 1])[0]:
                clusters[index] += clusters.pop(index + 1)
                merged = True
                break
    return [height for cluster in clusters for height in heights(cluster)]


@dataclass(frozen=True, slots=True)
class Curve:
    """One entity's line on an evolution panel.

    Attributes:
        values: The rolling values, one per game; ``None`` where there is
            no full window.
        mean: The overall mean, drawn dotted; ``None`` when undefined.
        entity: Whose line it is — its colour.
        name: The label prefix of its mean, and its legend entry.
        tag: A word written at the mean's left end, or ``None``.
        width: The rolling line's width.
    """

    values: Sequence[float | None]
    mean: float | None
    entity: Entity
    name: str
    tag: str | None = None
    width: float = 2.0


def evolution(
    ax: Axes,
    ctx: PlateContext,
    *,
    title: str,
    kind: str,
    axis: str,
    curves: Sequence[Curve],
    references: Sequence[tuple[float | None, str]],
    text: str,
    whose: str,
) -> None:
    """Rolling curves, each with its overall mean dotted, against corpus means.

    The overall means are labelled outside the plot, on the right, each
    with an arrow to its line and spread apart so labels never collide.
    With several entities a legend names each one's solid (rolling) and
    dotted (overall) lines side by side, above the curves.

    Args:
        ax: The panel.
        ctx: The plate's context.
        title: The panel's title.
        kind: ``"pct"``, ``"pts"`` or ``"count"`` — how values print.
        axis: The y-axis label.
        curves: The lines; later ones draw on top.
        references: Corpus values with their label prefix; ``None``
            values are skipped.
        text: The caption.
        whose: "of the duo" / "of each", for the subtitle.
    """

    t = ctx.t
    multi = len({curve.entity.color for curve in curves}) > 1
    template = "evolution_multi" if multi else "evolution_single"
    style_axes(ax, title, t(template, window=ctx.window, whose=whose))
    month_marks(ax, ctx.dates, t)
    fmt = {"pct": t.pct, "pts": t.points}.get(kind, t.num)
    values: list[float] = []
    labels: list[tuple[float, str, str, str]] = []
    solid: dict[str, Line2D] = {}
    dotted: dict[str, Line2D] = {}
    for value, name in references:
        if value is None:
            continue
        ax.axhline(value, color=GRAY, lw=1.2, ls=DASHES)
        values.append(value)
        labels.append((value, f"{name} {fmt(value)}", INK2, GRAY))
    for curve in curves:
        color = curve.entity.color
        points = [(index + 1, value) for index, value in enumerate(curve.values) if value is not None]
        if points:
            ax.plot([x for x, _ in points], [y for _, y in points], color=color, lw=curve.width)
            ax.plot(*points[-1], "o", color=color, ms=6, mec="white", mew=1.5)
            values += [y for _, y in points]
        if curve.mean is not None:
            ax.axhline(curve.mean, color=color, lw=1.4, ls=(0, (1, 2)))
            if curve.tag:
                ax.text(1.5, curve.mean, curve.tag, va="center", ha="left", color=INK,
                        fontsize=9.5, fontweight="bold", backgroundcolor="white")
            values.append(curve.mean)
            labels.append((curve.mean, f"{curve.name} {fmt(curve.mean)}", INK, color))
        solid.setdefault(curve.name, Line2D([], [], color=color, lw=curve.width))
        dotted.setdefault(curve.name, Line2D([], [], color=color, lw=1.6, ls=(0, (1, 2))))
    values = values or [0.0]
    pad = (max(values) - min(values)) * 0.12 + (1 if kind in ("pct", "pts") else 0.1)
    low, high = min(values) - pad, max(values) + pad
    if multi:
        # Headroom for the legend, so it never sits on a curve; the ticks
        # stop at the data's range.
        top = high
        high += (high - low) * 0.26
        ax.set_ylim(low, high)
        ax.set_yticks([tick for tick in ax.get_yticks() if low <= tick <= top])
    ax.set_ylim(low, high)
    ax.set_xlim(0, len(ctx.dates) + 1)
    labels.sort(key=lambda label: label[0])
    for (value, text_, color, line_color), height in zip(
        labels, spread([label[0] for label in labels], (high - low) * 0.065), strict=True
    ):
        ax.annotate(text_, xy=(1, value), xycoords=("axes fraction", "data"), xytext=(1.08, height),
                    textcoords=("axes fraction", "data"), va="center", ha="left", color=color,
                    fontsize=8.5, fontweight="bold",
                    arrowprops={"arrowstyle": "->", "color": line_color, "lw": 1, "shrinkA": 3,
                                "shrinkB": 1, "mutation_scale": 9})
    if multi:
        handles: list[object] = [(solid[name], dotted[name]) for name in solid]
        handles.append(Line2D([], [], color=GRAY, lw=1.2, ls=DASHES))
        names = [t("legend_entity", name=name) for name in solid] + [t("corpus")]
        ax.legend(handles, names, ncol=2, loc="upper left", bbox_to_anchor=(0, 0.95), fontsize=8.3,
                  handler_map={tuple: HandlerTuple(ndivide=None, pad=0.6)}, handlelength=4.4,
                  frameon=True, facecolor="white", edgecolor="none", framealpha=0.92)
    ax.set_ylabel(axis)
    ax.set_xlabel(t("game_axis"))
    caption(ax, text)


def slug(name: str, fallback: str) -> str:
    """A display name as a file-name fragment: lowercase ASCII and dashes.

    Args:
        name: The display name.
        fallback: Used, slugified the same way, when nothing of the name
            survives — a name written entirely in another script.

    Returns:
        The fragment; ``"player"`` if neither yields anything.
    """

    for text in (name, fallback):
        folded = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
        fragment = re.sub(r"[^a-z0-9]+", "-", folded.lower()).strip("-")
        if fragment:
            return fragment
    return "player"

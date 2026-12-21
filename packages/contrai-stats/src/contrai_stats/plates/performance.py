"""Plate 2 — the duo's performance: what their play earns.

Twelve panels on four rows: how results move over time (games won,
points margin per deal, attack and defence), what a game looks like when
won or lost, what their first bids lead to in the auction, and how
precise their contracts are. Every figure stands next to the same figure
over the corpus.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from matplotlib.axes import Axes
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle

from ..aggregate import (
    INTERVENED,
    MIN_CASES,
    OPENED,
    PRECISION_BUCKETS,
    GameStats,
    Tally,
    line_mean,
    rate,
    rolling,
    shares,
)
from ..facts import HEIGHT_BINS, OPENING_BINS, SLAM_BIN
from .style import (
    AQUA,
    DASHES,
    INK,
    INK2,
    Curve,
    PlateContext,
    caption,
    evolution,
    grouped,
    plate,
    save,
    style_axes,
    swatch,
)

#: The heat map's scale, from pale (rarely made) to deep blue.
_HEAT = LinearSegmentedColormap.from_list("success", ["#eaf2fd", "#84b9f3", "#1757ac"])

#: Final margins are binned in bands of this many points, clipped at ±2500.
_BAND, _EDGE = 250, 2500


def _ratio(count: float, total: float) -> float | None:
    """``count / total``, or ``None`` when the total is zero."""

    return count / total if total else None


def _pct(count: float, total: float) -> float | None:
    """``100 * count / total``, or ``None`` when the total is zero."""

    return 100 * count / total if total else None


def _games_won(ax: Axes, ctx: PlateContext) -> None:
    """Share of finished games won, rolling."""

    t, games = ctx.t, ctx.report.games
    won, lost = len(ctx.report.finished("won")), len(ctx.report.finished("lost"))
    values = rolling(games, lambda g: g.result == "won", lambda g: g.result in ("won", "lost"),
                     ctx.window)
    evolution(
        ax, ctx, title=t("won_title"), kind="pct", axis="%",
        curves=[Curve([None if v is None else 100 * v for v in values], _pct(won, won + lost),
                      ctx.pair, t("duo"))],
        references=[(50.0, t("corpus"))], text=t("won_caption", window=ctx.window),
        whose=t("whose_duo"),
    )


def _margin_per_deal(ax: Axes, ctx: PlateContext) -> None:
    """Points marked minus the opponents', per deal, rolling."""

    t, games = ctx.t, ctx.report.games
    evolution(
        ax, ctx, title=t("margin_title"), kind="pts", axis="pts",
        curves=[Curve(rolling(games, lambda g: g.round_margin, lambda g: g.line.deals, ctx.window),
                      _ratio(sum(g.round_margin for g in games), ctx.report.deals),
                      ctx.pair, t("duo"))],
        references=[(0.0, t("corpus"))], text=t("margin_caption"), whose=t("whose_duo"),
    )


def _attack_and_defence(ax: Axes, ctx: PlateContext) -> None:
    """Contracts made per declarer and for the pair; opponents' contracts set."""

    t, games, tally = ctx.t, ctx.report.games, ctx.reference.tally

    def as_pct(values: list[float | None]) -> list[float | None]:
        return [None if v is None else 100 * v for v in values]

    curves = [
        Curve(
            as_pct(rolling(games, lambda g, pid=p.player_id: g.made_by.get(pid, 0),
                           lambda g, pid=p.player_id: g.taken_by.get(pid, 0), ctx.window)),
            _pct(p.tally.made, p.tally.played), p, ctx.short(p), width=1.3,
        )
        for p in ctx.players
    ]
    pair = ctx.pair
    curves += [
        Curve(as_pct(rolling(games, lambda g: g.line.made, lambda g: g.line.taken, ctx.window)),
              _pct(pair.tally.made, pair.tally.played), pair, ctx.short(pair),
              tag=t("attack_tag"), width=2.6),
        Curve(as_pct(rolling(games, lambda g: g.line.opponents_set, lambda g: g.line.opponents,
                             ctx.window)),
              _pct(sum(g.line.opponents_set for g in games), sum(g.line.opponents for g in games)),
              pair, ctx.short(pair), tag=t("defence_tag"), width=2.6),
    ]
    evolution(
        ax, ctx, title=t("attack_title"), kind="pct", axis="%", curves=curves,
        references=[(_pct(tally.made, tally.played), t("corpus")),
                    (_pct(tally.failed, tally.played), t("corpus"))],
        text=t("attack_caption", a=ctx.first.label, b=ctx.second.label), whose=t("whose_each"),
    )


def _final_margin(ax: Axes, ctx: PlateContext) -> None:
    """Histogram of final margins, won games stacked on lost ones."""

    t = ctx.t
    margins = {
        result: [g.final_margin for g in ctx.report.finished(result) if g.final_margin is not None]
        for result in ("won", "lost")
    }
    means = {result: float(np.mean(v)) if v else None for result, v in margins.items()}
    style_axes(ax, t("final_title"), t(
        "final_sub",
        won=len(margins["won"]), won_mean=t.maybe(means["won"], lambda v: t.signed(v, 0)),
        lost=len(margins["lost"]), lost_mean=t.maybe(means["lost"], lambda v: t.signed(v, 0)),
    ))
    edges = list(range(-_EDGE, _EDGE + 1, _BAND))
    counts = {
        result: np.histogram(np.clip(v, -_EDGE + 1, _EDGE - 1), edges)[0] if v else
        np.zeros(len(edges) - 1, dtype=int)
        for result, v in margins.items()
    }
    centres = [edge + _BAND / 2 for edge in edges[:-1]]
    ax.bar(centres, counts["lost"], _BAND * 0.944, color=ctx.pair.pale)
    ax.bar(centres, counts["won"], _BAND * 0.944, bottom=counts["lost"], color=AQUA)
    top = max(int((counts["won"] + counts["lost"]).max()), 1)
    ax.set_ylim(0, top * 1.3)
    ax.axvline(0, color=INK2, lw=1)
    for value in means.values():
        if value is None:
            continue
        ax.axvline(value, color=INK, lw=1.2, ls=DASHES)
        ax.text(value, top * 1.12, t("final_mean", value=t.signed(value, 0)), color=INK,
                fontsize=8.5, ha="left" if value > 0 else "right", backgroundcolor="white")
    ax.text(0.98, 0.95, t("won_word"), transform=ax.transAxes, ha="right", color=INK,
            fontweight="bold")
    ax.text(0.02, 0.95, t("lost_word"), transform=ax.transAxes, color=INK, fontweight="bold")
    ax.set_xlabel(t("final_axis"))
    ax.set_ylabel(t("games_axis"))
    caption(ax, t("final_caption"))


#: The breakdown's rows: label key, game-line field, field it is a share of.
_ROWS = (
    ("row_taken", "taken", None),
    ("row_made", "made", "taken"),
    ("row_failed", "failed", "taken"),
    ("row_set", "opponents_set", "opponents"),
    ("row_given", "doubles_given", None),
    ("row_doubled", "doubles_taken", None),
)


def _share_of(games: tuple[GameStats, ...], name: str, base: str) -> float | None:
    """One game-line field as a percentage of another, summed over games."""

    return _pct(sum(getattr(g.line, name) for g in games),
                sum(getattr(g.line, base) for g in games))


def _breakdown(ax: Axes, ctx: PlateContext) -> None:
    """What an average game holds, won vs lost, against the corpus."""

    t, reference = ctx.t, ctx.reference
    finished = {result: ctx.report.finished(result) for result in ("won", "lost")}
    deals = {result: line_mean(games, "deals") for result, games in finished.items()}
    style_axes(ax, t("breakdown_title"), t(
        "breakdown_sub",
        won=t.maybe(deals["won"], t.num), lost=t.maybe(deals["lost"], t.num),
        corpus_won=t.maybe(reference.per_game("won", "deals"), t.num),
        corpus_lost=t.maybe(reference.per_game("lost", "deals"), t.num),
    ), grid="x")
    widest = 0.0
    for row, (key, name, base) in enumerate(_ROWS):
        for slot, result in enumerate(("won", "lost")):
            y = row + (slot - 0.5) * 0.38
            value = line_mean(finished[result], name)
            corpus = reference.per_game(result, name)
            if value is not None:
                ax.barh(y, value, 0.34, color=AQUA if result == "won" else ctx.pair.pale)
            if corpus is not None:
                ax.plot([corpus, corpus], [y - 0.21, y + 0.21], color=INK2, lw=2.4,
                        solid_capstyle="butt")
            if value is None:
                continue
            text = t.num(value)
            if base:
                share = _share_of(finished[result], name, base)
                text += f"  ({t.maybe(share, lambda v: t.pct(v, 0))})"
            ax.text(max(value, corpus or 0) + 0.07, y, text, va="center", fontsize=8.3, color=INK)
            widest = max(widest, value, corpus or 0)
    ax.set_yticks(range(len(_ROWS)), [t(key) for key, _, _ in _ROWS])
    ax.invert_yaxis()
    ax.set_xlim(0, max(widest, 1) * 1.3)
    ax.set_xlabel(t("breakdown_axis"))
    ax.legend([swatch(AQUA), swatch(ctx.pair.pale), Line2D([], [], color=INK2, lw=2.4)],
              [t("legend_won"), t("legend_lost"), t("legend_corpus_same")],
              frameon=False, fontsize=8.5, loc="lower right")
    caption(ax, t("breakdown_caption"))


def _heights(ctx: PlateContext) -> list[str]:
    """The height bins as printed: the Slam bin named."""

    return [ctx.t("slam") if b == SLAM_BIN else b for b in HEIGHT_BINS]


def _success_by_height(ax: Axes, ctx: PlateContext) -> None:
    """Share of contracts made, per height."""

    t = ctx.t
    style_axes(ax, t("success_title"), t("success_sub", rates=ctx.listing(
        lambda tally: _pct(tally.made, tally.played), t.pct)))
    grouped(ax, _heights(ctx), ctx.series(
        lambda tally: [rate(tally.height_made[b], tally.height_n[b]) for b in HEIGHT_BINS]),
        fmt=lambda v: f"{v:.0f}")
    ax.set_ylim(0, 112)
    ax.set_ylabel(t("pct_axis"))
    ax.set_xlabel(t("height_axis"))
    caption(ax, t("success_caption", min=MIN_CASES))


def _opening_kept(ax: Axes, ctx: PlateContext) -> None:
    """Per opening level, how often the side ends up playing the contract."""

    t = ctx.t
    style_axes(ax, t("kept_title"), t("kept_sub", min=MIN_CASES))
    grouped(ax, OPENING_BINS, ctx.series(
        lambda tally: [rate(tally.opening_kept[b], tally.opening_n[b]) for b in OPENING_BINS]),
        fmt=lambda v: f"{v:.0f}")
    ax.set_ylim(0, 112)
    ax.set_ylabel(t("pct_axis"))
    ax.set_xlabel(t("opening_axis"))
    caption(ax, t("kept_caption"))


def _open_or_over(tally: Tally) -> list[float | None]:
    """Kept and made rates, opening vs bidding over an opponent."""

    return [
        rate(tally.opened_kept[OPENED], tally.opened_n[OPENED]),
        rate(tally.opened_kept[INTERVENED], tally.opened_n[INTERVENED]),
        rate(tally.opened_made[OPENED], tally.opened_kept[OPENED]),
        rate(tally.opened_made[INTERVENED], tally.opened_kept[INTERVENED]),
    ]


def _opening_or_over(ax: Axes, ctx: PlateContext) -> None:
    """Opening the auction vs bidding over an opponent."""

    t = ctx.t
    style_axes(ax, t("open_title"), t("open_sub"))
    grouped(ax, [t("open_kept"), t("over_kept"), t("open_made"), t("over_made")],
            ctx.series(_open_or_over), fmt=lambda v: f"{v:.0f}")
    # Two-line category names: at the default size neighbours touch.
    ax.tick_params(axis="x", labelsize=8)
    ax.set_ylim(0, 112)
    ax.set_ylabel(t("pct_axis"))
    counts = " ".join(
        t("open_count", name=p.label, opened=p.tally.opened_n[OPENED],
          over=p.tally.opened_n[INTERVENED])
        for p in ctx.players
    )
    caption(ax, t("open_caption", counts=counts))


def _path(ax: Axes, ctx: PlateContext) -> None:
    """Heat map: opening level → contract finally played, count and % made."""

    t, tally = ctx.t, ctx.pair.tally
    style_axes(ax, t("path_title"), t("path_sub"), grid=None)
    for row, start in enumerate(OPENING_BINS):
        for column, final in enumerate(HEIGHT_BINS):
            count = tally.path_n[f"{start}>{final}"]
            if count == 0:
                continue
            made = tally.path_made[f"{start}>{final}"] / count
            enough = count >= MIN_CASES
            ax.add_patch(Rectangle((column, row), 0.96, 0.92,
                                   color=_HEAT(made) if enough else "#f2f2f2"))
            ax.text(column + 0.48, row + 0.46, f"{count}\n{t.pct(made * 100, 0)}",
                    ha="center", va="center", fontsize=8,
                    color="white" if enough and made > 0.6 else INK)
    ax.set_xlim(0, len(HEIGHT_BINS))
    ax.set_ylim(len(OPENING_BINS), 0)
    ax.set_xticks(np.arange(len(HEIGHT_BINS)) + 0.48, _heights(ctx))
    ax.set_yticks(np.arange(len(OPENING_BINS)) + 0.46, OPENING_BINS)
    ax.set_xlabel(t("path_x"))
    ax.set_ylabel(t("path_y"))
    caption(ax, t("path_caption", min=MIN_CASES))


def _precision_over_time(ax: Axes, ctx: PlateContext) -> None:
    """Mean precision, rolling, per declarer and for the pair."""

    t, games = ctx.t, ctx.report.games
    curves = [
        Curve(rolling(games, lambda g, pid=p.player_id: g.precision_sum_by.get(pid, 0),
                      lambda g, pid=p.player_id: g.precision_n_by.get(pid, 0), ctx.window),
              p.tally.precision_mean, p, ctx.short(p), width=1.3)
        for p in ctx.players
    ]
    curves.append(Curve(
        rolling(games, lambda g: sum(g.precision_sum_by.values()),
                lambda g: sum(g.precision_n_by.values()), ctx.window),
        ctx.pair.tally.precision_mean, ctx.pair, ctx.short(ctx.pair), width=2.6))
    evolution(
        ax, ctx, title=t("precision_time_title"), kind="pts", axis="pts", curves=curves,
        references=[(ctx.reference.tally.precision_mean, t("corpus"))],
        text=t("precision_time_caption", window=ctx.window, a=ctx.first.label, b=ctx.second.label),
        whose=t("whose_each"),
    )


def _precision_distribution(ax: Axes, ctx: PlateContext) -> None:
    """Distribution of precision, in 10-point buckets."""

    t = ctx.t
    style_axes(ax, t("precision_title"), t("precision_sub", means=ctx.listing(
        lambda tally: tally.precision_mean, t.points)))
    keys = [str(b) for b in PRECISION_BUCKETS]
    ax.axvline(0, color=INK2, lw=1)
    for entity in (*ctx.trio, ctx.corpus):
        corpus = entity is ctx.corpus
        ax.plot([b + 5 for b in PRECISION_BUCKETS], shares(entity.tally.precision_hist, keys),
                color=entity.color, lw=1.6 if corpus else 2, ls=DASHES if corpus else "-",
                label=entity.label)
    ax.legend(frameon=False, fontsize=8.5, loc="upper right")
    ax.set_xlabel(t("precision_axis"))
    ax.set_ylabel(t("pct_axis"))
    caption(ax, t("precision_caption"))


def _precision_by_height(ax: Axes, ctx: PlateContext) -> None:
    """Mean precision, per height."""

    t = ctx.t
    style_axes(ax, t("precision_height_title"), t("precision_height_sub", min=MIN_CASES))

    def by_height(tally: Tally) -> list[float | None]:
        return [
            tally.precision_sum[b] / tally.precision_n[b]
            if b != SLAM_BIN and tally.precision_n[b] >= MIN_CASES else None
            for b in HEIGHT_BINS
        ]

    grouped(ax, _heights(ctx), ctx.series(by_height), fmt=lambda v: f"{v:+.0f}")
    ax.axhline(0, color=INK2, lw=1)
    ax.set_ylabel(t("points_axis"))
    ax.set_xlabel(t("precision_height_axis"))
    low, high = ax.get_ylim()
    ax.set_ylim(min(low, -5) * 1.15, max(high, 5) * 1.2)
    caption(ax, t("precision_height_caption"))


def draw_performance(ctx: PlateContext, path: Path) -> None:
    """Draw plate 2 and save it as PNG.

    Args:
        ctx: The plate's context.
        path: The PNG to write.
    """

    t = ctx.t
    won, lost = len(ctx.report.finished("won")), len(ctx.report.finished("lost"))
    with plate(19.5, 25.5, 4, 3) as (figure, axes):
        _games_won(axes[0][0], ctx)
        _margin_per_deal(axes[0][1], ctx)
        _attack_and_defence(axes[0][2], ctx)
        _final_margin(axes[1][0], ctx)
        _breakdown(axes[1][1], ctx)
        _success_by_height(axes[1][2], ctx)
        _opening_kept(axes[2][0], ctx)
        _opening_or_over(axes[2][1], ctx)
        _path(axes[2][2], ctx)
        _precision_over_time(axes[3][0], ctx)
        _precision_distribution(axes[3][1], ctx)
        _precision_by_height(axes[3][2], ctx)
        figure.suptitle(
            t("performance_title", pair=ctx.pair.label, won=won, finished=won + lost,
              share=t.maybe(_pct(won, won + lost), t.pct), period=ctx.period),
            x=0.01, ha="left", color=INK, fontsize=14, fontweight="bold",
        )
        figure.tight_layout(rect=(0, 0, 0.97, 0.98), h_pad=8, w_pad=7)
        save(figure, path)

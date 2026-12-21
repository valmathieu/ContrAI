"""Plate 1 — the duo's profile: how they play.

Six panels, descriptive rather than judgemental: who declares and how
that moves over time, how many contracts a game holds when it is won or
lost, the levels they first bid at, the heights they play, and the
trumps the declarer holds. Every figure stands next to the same figure
over the corpus.
"""

from __future__ import annotations

from pathlib import Path

from matplotlib.axes import Axes

from ..aggregate import (
    OPENED,
    RESULTS,
    TRUMPS_CAP,
    box_stats,
    expand,
    rolling,
    shares,
)
from ..facts import HEIGHT_BINS, OPENING_BINS, SLAM_BIN
from .style import (
    INK,
    Curve,
    PlateContext,
    caption,
    evolution,
    grouped,
    plate,
    save,
    style_axes,
    subtitle_line,
    swatch,
)


def _ratio(count: float, total: float) -> float | None:
    """``count / total``, or ``None`` when the total is zero."""

    return count / total if total else None


def _who_declares(ax: Axes, ctx: PlateContext) -> None:
    """Contracts played by each player and by the pair."""

    t, reference = ctx.t, ctx.reference
    style_axes(ax, t("who_title"), t("who_sub"), grid="x")
    corpus_share = _ratio(
        sum(reference.lines[r]["taken"] for r in RESULTS),
        sum(reference.lines[r]["deals"] for r in RESULTS),
    )
    pair_total = ctx.pair.tally.played
    for row, entity in enumerate(ctx.trio):
        count = entity.tally.played
        ax.barh(row, count, color=entity.color, height=0.55)
        if entity is ctx.pair:
            detail = t(
                "who_pair_line",
                share=t.maybe(_ratio(100 * count, ctx.report.deals), t.pct),
                deals=ctx.report.deals,
                corpus=t.maybe(None if corpus_share is None else 100 * corpus_share, t.pct),
            )
        else:
            detail = t("who_player_line", share=t.maybe(_ratio(100 * count, pair_total), t.pct))
        ax.text(count + max(pair_total, 1) * 0.02, row, t("who_bar", count=count, detail=detail),
                va="center", color=INK, fontsize=8.8)
    ax.set_yticks(range(3), [e.label.replace(" + ", "\n+ ") for e in ctx.trio])
    ax.invert_yaxis()
    ax.set_xlim(0, max(pair_total, 1) * 1.95)
    ax.set_xlabel(t("contracts_axis"))
    caption(ax, t("who_caption"))


def _who_over_time(ax: Axes, ctx: PlateContext) -> None:
    """Contracts per game, rolling, per player and for the pair."""

    t, games, reference = ctx.t, ctx.report.games, ctx.reference
    n = len(games)
    curves = [
        Curve(
            rolling(games, lambda g, pid=player.player_id: g.taken_by.get(pid, 0),
                    lambda g: 1, ctx.window),
            player.tally.played / n, player, ctx.short(player),
        )
        for player in ctx.players
    ]
    curves.append(
        Curve(rolling(games, lambda g: g.line.taken, lambda g: 1, ctx.window),
              ctx.pair.tally.played / n, ctx.pair, ctx.short(ctx.pair))
    )
    team = _ratio(sum(reference.lines[r]["taken"] for r in RESULTS), sum(reference.results.values()))
    evolution(
        ax, ctx, title=t("who_time_title"), kind="count", axis=t("who_time_axis"), curves=curves,
        references=[(team, t("corpus_team")), (None if team is None else team / 2, t("corpus_player"))],
        text=t("who_time_caption", window=ctx.window), whose=t("whose_each"),
    )


#: Box positions: the pair and the corpus side by side, won then lost.
_BOX_X = {("won", "pair"): 0.0, ("won", "corpus"): 0.45, ("lost", "pair"): 1.85,
          ("lost", "corpus"): 2.3}


def _contracts_per_game(ax: Axes, ctx: PlateContext) -> None:
    """Box plots of contracts taken per game, won vs lost, duo vs corpus."""

    t = ctx.t
    style_axes(ax, t("box_title"), t("box_sub"))
    for result in RESULTS:
        samples = {
            "pair": [game.line.taken for game in ctx.report.finished(result)],
            "corpus": expand(ctx.reference.taken_hist[result]),
        }
        for who, entity in (("pair", ctx.pair), ("corpus", ctx.corpus)):
            if not samples[who]:
                continue
            stats = box_stats(samples[who])
            x = _BOX_X[(result, who)]
            ax.bxp(
                [{"whislo": stats.p10, "q1": stats.q1, "med": stats.median, "q3": stats.q3,
                  "whishi": stats.p90, "mean": stats.mean, "fliers": []}],
                positions=[x], widths=0.34, patch_artist=True, showmeans=True, showfliers=False,
                boxprops={"facecolor": entity.pale, "edgecolor": entity.color, "lw": 1.5},
                medianprops={"color": INK, "lw": 2},
                whiskerprops={"color": entity.color, "lw": 1.5},
                capprops={"color": entity.color, "lw": 1.5},
                meanprops={"marker": "o", "markerfacecolor": entity.color,
                           "markeredgecolor": "white", "markersize": 8},
            )
            left = who == "pair"
            ax.text(x + (-0.23 if left else 0.23), stats.median,
                    t("box_stats", q3=t.quartile(stats.q3), median=t.quartile(stats.median),
                      q1=t.quartile(stats.q1), mean=t.num(stats.mean)),
                    ha="right" if left else "left", va="center", fontsize=8.3, color=INK)
    ax.set_xticks([0.225, 2.075], [t("box_won", count=len(ctx.report.finished("won"))),
                                   t("box_lost", count=len(ctx.report.finished("lost")))])
    ax.set_xlim(-0.85, 3.15)
    ax.set_ylim(0, ax.get_ylim()[1] * 1.12)
    ax.set_ylabel(t("box_axis"))
    ax.legend([swatch(e.pale, e.color) for e in (ctx.pair, ctx.corpus)],
              [ctx.pair.label, ctx.corpus.label], frameon=False, fontsize=8.5,
              loc="upper center", ncol=2)
    caption(ax, t("box_caption"))


def _first_bids(ax: Axes, ctx: PlateContext) -> None:
    """Distribution of opening levels, and how often each one opens."""

    t = ctx.t
    style_axes(ax, t("opening_title"), "")
    grouped(ax, OPENING_BINS, ctx.series(lambda tally: shares(tally.opening_n, OPENING_BINS)))
    subtitle_line(ax, t("opening_sub", shares=ctx.listing(
        lambda tally: _ratio(100 * tally.opened_n[OPENED], tally.openings),
        lambda v: t.pct(v, 0))))
    ax.set_xlabel(t("opening_axis"))
    ax.set_ylabel(t("pct_axis"))
    caption(ax, t("opening_caption"))


def _heights(ax: Axes, ctx: PlateContext) -> None:
    """Distribution of contract heights."""

    t = ctx.t
    style_axes(ax, t("height_title"), "")
    categories = [t("slam") if b == SLAM_BIN else b for b in HEIGHT_BINS]
    grouped(ax, categories, ctx.series(lambda tally: shares(tally.height_n, HEIGHT_BINS)))
    subtitle_line(ax, t("height_sub", means=ctx.listing(
        lambda tally: _ratio(tally.value_sum, tally.value_n), lambda v: t.num(v, 0))))
    ax.set_ylabel(t("pct_axis"))
    ax.set_xlabel(t("height_axis"))
    caption(ax, t("height_caption"))


def _trumps(ax: Axes, ctx: PlateContext) -> None:
    """Trumps in the declarer's hand."""

    t = ctx.t
    keys = [str(k) for k in range(TRUMPS_CAP + 1)]
    style_axes(ax, t("trumps_title"), "")
    grouped(ax, keys[:-1] + [f"{TRUMPS_CAP}+"], ctx.series(lambda tally: shares(tally.trumps, keys)))
    subtitle_line(ax, t("trumps_sub", means=ctx.listing(
        lambda tally: _ratio(tally.trumps_sum, tally.trumps_n), t.num)))
    ax.set_xlabel(t("trumps_axis"))
    ax.set_ylabel(t("pct_axis"))
    caption(ax, t("trumps_caption"))


def draw_profile(ctx: PlateContext, path: Path) -> None:
    """Draw plate 1 and save it as PNG.

    Args:
        ctx: The plate's context.
        path: The PNG to write.
    """

    t = ctx.t
    with plate(19.5, 13.5, 2, 3) as (figure, axes):
        _who_declares(axes[0][0], ctx)
        _who_over_time(axes[0][1], ctx)
        _contracts_per_game(axes[0][2], ctx)
        _first_bids(axes[1][0], ctx)
        _heights(axes[1][1], ctx)
        _trumps(axes[1][2], ctx)
        figure.suptitle(
            t("profile_title", pair=ctx.pair.label, games=len(ctx.report.games), period=ctx.period,
              deals=ctx.report.deals, contracts=ctx.pair.tally.played),
            x=0.01, ha="left", color=INK, fontsize=14, fontweight="bold",
        )
        figure.tight_layout(rect=(0, 0, 0.98, 0.97), h_pad=8, w_pad=7)
        save(figure, path)

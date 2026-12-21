"""Every word the plates print, in English and in French.

The plates are read by players, so they speak the players' language:
English by default, French on request (``--lang fr``). Code, docstrings
and docs stay English regardless — only the rendered text switches. All
of it lives in :data:`TEXTS`, one template per key and language, so a
caption is reworded here without touching the drawing code, and a test
can check that both languages define the same keys with the same
``{placeholders}``.

Numbers follow the language too: ``4.2`` and ``75.6%`` in English,
``4,2`` and ``75,6 %`` in French.
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Callable
from typing import Final

#: The languages the plates can be drawn in, the default first.
LANGS: tuple[str, ...] = ("en", "fr")

#: Shown in place of a figure there is not enough data for.
MISSING: Final = "—"

#: Month abbreviations, January first.
MONTHS: dict[str, tuple[str, ...]] = {
    "en": ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"),
    "fr": ("janv.", "févr.", "mars", "avril", "mai", "juin", "juil.", "août", "sept.", "oct.",
           "nov.", "déc."),
}

TEXTS: dict[str, dict[str, str]] = {
    "en": {
        "date_format": "%Y-%m-%d",
        "period": "from {start} to {end}",
        "pair": "pair",
        "corpus": "corpus",
        "duo": "duo",
        "slam": "Slam",
        "whose_duo": "of the duo",
        "whose_each": "of each",
        "evolution_multi": "rolling mean over {window} games and overall mean {whose}, against the corpus",
        "evolution_single": "solid: last {window} games  ·  dotted: overall mean {whose}  ·  grey dashes: corpus",
        "legend_entity": "{name}: rolling / overall",
        "game_axis": "game no. (chronological order)",
        "pct_axis": "%",
        "points_axis": "points",
        "list_item": "{name} {value}",
        # --- plate 1: profile ---
        "profile_title": "{pair} · Profile: how they play  —  {games} games together {period}, {deals} deals, {contracts} contracts played",
        "who_title": "Who declares?",
        "who_sub": "contracts each player played as declarer",
        "who_bar": "{count} contracts\n{detail}",
        "who_player_line": "{share} of the pair's contracts",
        "who_pair_line": "{share} of the {deals} deals played\n(corpus: a team declares {corpus})",
        "contracts_axis": "contracts",
        "who_caption": "Contracts each player played, i.e. the deals where they were the declarer. Shows who carries the duo's game; the last row adds up the pair and relates it to every deal played.",
        "who_time_title": "Who declares, over time",
        "who_time_axis": "contracts per game",
        "corpus_team": "corpus, team",
        "corpus_player": "corpus, player",
        "who_time_caption": "Contracts played per game by each player and by the pair, over the last {window} games. The gap between blue and orange shows who carries the game; when it narrows, declaring is shared. Grey: an average corpus team, and half of it for one player.",
        "box_title": "Contracts taken per game",
        "box_sub": "box: 1st to 3rd quartile · line: median · whiskers: 10th to 90th percentile · dot: mean",
        "box_stats": "Q3 {q3}\nmed. {median}\nQ1 {q1}\nmean {mean}",
        "box_won": "games won\n({count} for the pair)",
        "box_lost": "games lost\n({count} for the pair)",
        "box_axis": "contracts taken in the game",
        "box_caption": "How many contracts the duo plays in a game, depending on whether it wins or loses it. The box holds half the games, the line the middle value, the whiskers 8 games out of 10. The corpus counts every team of every game.",
        "opening_title": "First bids",
        "opening_sub": "in % · opens the auction (otherwise bids over an opponent): {shares}",
        "opening_axis": "the player's first bid for the duo",
        "opening_caption": "The level at which each player makes their first bid for the duo in a deal, whether opening the auction or speaking after an opponent. Taller bars to the right: they enter the auction high.",
        "height_title": "Height of the contracts played",
        "height_sub": "in % of each one's contracts · mean height, Slams aside: {means}",
        "height_axis": "contract height",
        "height_caption": "Contracts played by announced height, in % of each one's contracts. The Performance plate uses the same columns for success and precision.",
        "trumps_title": "Trumps in the declarer's hand",
        "trumps_sub": "suit contracts, in % · mean: {means}",
        "trumps_axis": "trumps in hand when declaring",
        "trumps_caption": "Trumps in the declarer's hand when taking the contract (suit contracts). Bars taller than the corpus to the right: they declare with more trumps than average.",
        # --- plate 2: performance ---
        "performance_title": "{pair} · Performance: what it earns  —  {won} games won out of {finished} ({share}), {period}",
        "won_title": "Games won",
        "won_caption": "Share of games the duo won. The curve follows the last {window} games; above the grey, they win more than the average of all teams.",
        "margin_title": "Points margin per deal",
        "margin_caption": "Points the duo scored minus the opponents', averaged per deal. Positive: they pull ahead every deal. The corpus is 0 by construction.",
        "attack_title": "Attack and defence",
        "attack_tag": "attack",
        "defence_tag": "defence",
        "attack_caption": "Top, attack: share of contracts made when the duo plays the contract, for the pair (thick green) and by declarer ({a} in blue, {b} in orange). Bottom, defence: share of the opponents' contracts the duo sets. Above its grey dash is better than average.",
        "final_title": "Final game margin",
        "final_sub": "{won} won, mean {won_mean}  ·  {lost} lost, mean {lost_mean}",
        "final_mean": " mean {value} ",
        "won_word": "won",
        "lost_word": "lost",
        "final_axis": "the duo's score minus the opponents' at the end of the game",
        "games_axis": "games",
        "final_caption": "Score margin at the end of the game (duo minus opponents), one bar per 250-point band. Dark: games won, light: lost; the dashed lines mark each group's mean.",
        "breakdown_title": "What a game looks like",
        "breakdown_sub": "mean per game · a game won lasts {won} deals, a lost one {lost} (corpus {corpus_won} and {corpus_lost})",
        "row_taken": "contracts taken\nby the duo",
        "row_made": "of which made",
        "row_failed": "of which failed",
        "row_set": "opponents' contracts\nset",
        "row_given": "doubles given\nby the duo",
        "row_doubled": "doubles taken",
        "breakdown_axis": "mean count per game",
        "legend_won": "games won",
        "legend_lost": "games lost",
        "legend_corpus_same": "corpus, same result",
        "breakdown_caption": "An average game, depending on whether the duo wins it (dark) or loses it (light): contracts it plays, made or failed, opponents' contracts it sets, doubles. In brackets, the % of the contracts concerned. The grey tick: the average of all teams for the same result.",
        "success_title": "Success rate by height",
        "success_sub": "contracts made, in % · overall: {rates}",
        "success_caption": "For each height, % of contracts made. Missing bar: fewer than {min} contracts, too few to conclude.",
        "kept_title": "Opening level → auction won",
        "kept_sub": "% of times the final contract goes to the side · missing bar: fewer than {min} cases",
        "kept_caption": "For each first bid the player makes for the duo (80, 90…), % of deals where the duo ends up playing the contract. Low: the opponents often outbid them.",
        "open_title": "Opening or bidding over",
        "open_sub": "the side's first bid: opens the auction, or speaks after an opponent",
        "open_kept": "opens:\nkeeps the contract",
        "over_kept": "bids over:\nkeeps the contract",
        "open_made": "opens:\ncontract made",
        "over_made": "bids over:\ncontract made",
        "open_caption": "The player's first bid for the duo: opening the auction, or after an opponent's bid. Left, % of deals where the duo keeps the contract; right, % of those contracts made. {counts}",
        "open_count": "{name}: opens {opened} times, bids over {over}.",
        "path_title": "Path: opening level → contract played",
        "path_sub": "contracts the duo played · count and % made · colour: success rate",
        "path_x": "final contract played",
        "path_y": "opening level",
        "path_caption": "Rows: the duo's first bid; columns: the contract finally played. Each cell gives the number of contracts and the % made. On the diagonal they play their opening level; to the right they climbed during the auction. Grey cells: fewer than {min} contracts.",
        "precision_time_title": "Precision over time",
        "precision_time_caption": "Mean margin (points made − bid) of numeric contracts over the last {window} games: the pair (thick green) and each declarer ({a} in blue, {b} in orange). Rising: cautious bids. Falling towards 0: bids cut finer, or more failures.",
        "precision_title": "Precision: points made − bid",
        "precision_sub": "numeric contracts · mean margin: {means}",
        "precision_axis": "points made (cards + belote) minus the value bid · edges: ≤ −100 and ≥ +100",
        "precision_caption": "Contract by contract: points made (cards + belote) minus the value bid. Right of 0, the safety margin; left of it, by how much the contract failed. A peak far to the right signals cautious bidding.",
        "precision_height_title": "Precision by height",
        "precision_height_sub": "mean margin (points made − bid) · missing bar: fewer than {min} contracts",
        "precision_height_axis": "contract height (Slam: not applicable)",
        "precision_height_caption": "Mean margin (points made − bid) for each height. A margin that melts as the bid rises: they bid as tight as they can. Negative: on average, they fail at that height.",
    },
    "fr": {
        "date_format": "%d/%m/%Y",
        "period": "du {start} au {end}",
        "pair": "paire",
        "corpus": "corpus",
        "duo": "duo",
        "slam": "Capot",
        "whose_duo": "du duo",
        "whose_each": "de chacun",
        "evolution_multi": "moyenne glissante sur {window} parties et moyenne globale {whose}, face au corpus",
        "evolution_single": "trait plein : {window} dernières parties  ·  pointillé : moyenne globale {whose}  ·  tirets gris : corpus",
        "legend_entity": "{name} : glissante / globale",
        "game_axis": "partie n° (ordre chronologique)",
        "pct_axis": "%",
        "points_axis": "points",
        "list_item": "{name} {value}",
        # --- planche 1 : profil ---
        "profile_title": "{pair} · Profil : comment ils jouent  —  {games} parties ensemble {period}, {deals} donnes, {contracts} contrats joués",
        "who_title": "Qui prend ?",
        "who_sub": "contrats joués par chacun, c'est lui le preneur",
        "who_bar": "{count} contrats\n{detail}",
        "who_player_line": "{share} des contrats de la paire",
        "who_pair_line": "{share} des {deals} donnes jouées\n(corpus : une équipe prend {corpus})",
        "contracts_axis": "contrats",
        "who_caption": "Nombre de contrats joués par chaque joueur, c'est-à-dire les donnes où il est le preneur. Montre qui porte le jeu du duo ; la dernière ligne cumule la paire et la rapporte à toutes les donnes jouées.",
        "who_time_title": "Qui prend, dans le temps",
        "who_time_axis": "contrats par partie",
        "corpus_team": "corpus, équipe",
        "corpus_player": "corpus, joueur",
        "who_time_caption": "Contrats pris par partie, par chaque joueur et par la paire, sur les {window} dernières parties. L'écart entre le bleu et l'orange montre qui porte le jeu ; s'il se resserre, la prise se partage. Gris : une équipe moyenne du corpus, et la moitié pour un joueur.",
        "box_title": "Contrats pris par partie",
        "box_sub": "boîte : 1er à 3e quartile · trait : médiane · moustaches : 10e à 90e centile · point : moyenne",
        "box_stats": "Q3 {q3}\nméd. {median}\nQ1 {q1}\nmoy. {mean}",
        "box_won": "parties gagnées\n({count} pour la paire)",
        "box_lost": "parties perdues\n({count} pour la paire)",
        "box_axis": "contrats pris dans la partie",
        "box_caption": "Combien de contrats le duo joue dans une partie, selon qu'il la gagne ou la perd. La boîte contient la moitié des parties, le trait la valeur du milieu, les moustaches 8 parties sur 10. Le corpus compte chaque équipe de chaque partie.",
        "opening_title": "Premières enchères",
        "opening_sub": "en % · ouvre l'enchère (sinon intervient) : {shares}",
        "opening_axis": "première enchère du joueur pour le duo",
        "opening_caption": "À quel palier chaque joueur fait sa première enchère pour le duo dans une donne, qu'il ouvre l'enchère ou parle après un adversaire. Des barres plus hautes à droite : il entre haut dans l'enchère.",
        "height_title": "Hauteur des contrats joués",
        "height_sub": "en % des contrats de chacun · hauteur moyenne hors Capot : {means}",
        "height_axis": "hauteur du contrat",
        "height_caption": "Répartition des contrats joués selon la hauteur annoncée, en % des contrats de chacun. La planche Performance reprend les mêmes colonnes pour la réussite et la précision.",
        "trumps_title": "Atouts dans la main du preneur",
        "trumps_sub": "contrats à la couleur, en % · moyenne : {means}",
        "trumps_axis": "atouts en main au moment de prendre",
        "trumps_caption": "Nombre d'atouts dans la main du preneur au moment de prendre (contrats à la couleur). Des barres plus hautes à droite que le corpus : il prend avec plus d'atouts que la moyenne.",
        # --- planche 2 : performance ---
        "performance_title": "{pair} · Performance : ce que ça rapporte  —  {won} parties gagnées sur {finished} ({share}), {period}",
        "won_title": "Parties gagnées",
        "won_caption": "Part des parties gagnées par le duo. La courbe suit les {window} dernières parties ; au-dessus du gris, ils gagnent plus que la moyenne de toutes les équipes.",
        "margin_title": "Écart de points par donne",
        "margin_caption": "Points marqués par le duo moins ceux de l'adversaire, en moyenne par donne. Positif : ils prennent de l'avance à chaque donne. Le corpus vaut 0 par construction.",
        "attack_title": "Attaque et défense",
        "attack_tag": "attaque",
        "defence_tag": "défense",
        "attack_caption": "En haut, attaque : part des contrats remplis quand le duo joue le contrat, pour la paire (vert épais) et selon le preneur ({a} en bleu, {b} en orange). En bas, défense : part des contrats adverses que le duo fait chuter. Au-dessus de son tiret gris, c'est mieux que la moyenne.",
        "final_title": "Écart final des parties",
        "final_sub": "{won} gagnées, moyenne {won_mean}  ·  {lost} perdues, moyenne {lost_mean}",
        "final_mean": " moy. {value} ",
        "won_word": "gagnées",
        "lost_word": "perdues",
        "final_axis": "score du duo moins celui des adversaires en fin de partie",
        "games_axis": "parties",
        "final_caption": "Écart de score en fin de partie (duo moins adversaires), une barre par tranche de 250 points. Foncé : parties gagnées, clair : perdues ; les pointillés marquent la moyenne de chaque groupe.",
        "breakdown_title": "Bilan d'une partie",
        "breakdown_sub": "moyenne par partie · une partie gagnée dure {won} donnes, une perdue {lost} (corpus {corpus_won} et {corpus_lost})",
        "row_taken": "contrats pris\npar le duo",
        "row_made": "dont réussis",
        "row_failed": "dont chutés",
        "row_set": "contrats adverses\nmis dedans",
        "row_given": "contres posés\npar le duo",
        "row_doubled": "contres subis",
        "breakdown_axis": "nombre moyen par partie",
        "legend_won": "parties gagnées",
        "legend_lost": "parties perdues",
        "legend_corpus_same": "corpus, même issue",
        "breakdown_caption": "Une partie moyenne, selon que le duo la gagne (foncé) ou la perd (clair) : contrats qu'il joue, réussis ou chutés, contrats adverses qu'il fait chuter, contres. Entre parenthèses, le % des contrats concernés. Le trait gris : la moyenne de toutes les équipes pour la même issue.",
        "success_title": "Taux de réussite par hauteur",
        "success_sub": "contrats réussis, en % · global : {rates}",
        "success_caption": "Pour chaque hauteur, % des contrats réussis. Barre absente : moins de {min} contrats, trop peu pour conclure.",
        "kept_title": "Palier d'ouverture → enchère gagnée",
        "kept_sub": "% des fois où le contrat final revient au camp · barre absente : moins de {min} cas",
        "kept_caption": "Pour chaque première enchère du joueur au nom du duo (80, 90…), % des donnes où le duo finit par jouer le contrat. Bas : l'adversaire surenchérit souvent derrière.",
        "open_title": "Ouvrir ou intervenir",
        "open_sub": "première enchère du camp : ouvre l'enchère, ou parle après un adversaire",
        "open_kept": "ouvre :\ngarde le contrat",
        "over_kept": "intervient :\ngarde le contrat",
        "open_made": "ouvre :\ncontrat réussi",
        "over_made": "intervient :\ncontrat réussi",
        "open_caption": "Première enchère du joueur pour le duo : en ouvrant l'enchère, ou après une enchère adverse. À gauche, % de donnes où le duo garde le contrat ; à droite, % de ces contrats réussis. {counts}",
        "open_count": "{name} : ouvre {opened} fois, intervient {over}.",
        "path_title": "Parcours : palier d'ouverture → contrat joué",
        "path_sub": "contrats joués par le duo · nombre et % réussis · couleur : taux de réussite",
        "path_x": "contrat final joué",
        "path_y": "palier d'ouverture",
        "path_caption": "Lignes : première enchère du duo ; colonnes : contrat finalement joué. Chaque case donne le nombre de contrats et le % réussi. Sur la diagonale ils jouent leur palier d'ouverture, à droite ils sont montés en cours d'enchère. Cases grises : moins de {min} contrats.",
        "precision_time_title": "Précision dans le temps",
        "precision_time_caption": "Marge moyenne (points faits − annonce) des contrats chiffrés, sur les {window} dernières parties : la paire (vert épais) et chaque preneur ({a} en bleu, {b} en orange). Elle monte : annonces prudentes. Elle descend vers 0 : annonces au plus juste, ou plus de chutes.",
        "precision_title": "Précision : points faits − annonce",
        "precision_sub": "contrats chiffrés · marge moyenne : {means}",
        "precision_axis": "points faits (cartes + belote) moins valeur annoncée · bords : ≤ −100 et ≥ +100",
        "precision_caption": "Contrat par contrat : points faits (cartes + belote) moins la valeur annoncée. À droite du 0, la marge de sécurité ; à gauche, de combien le contrat a chuté. Un pic loin à droite signale des annonces prudentes.",
        "precision_height_title": "Précision par hauteur",
        "precision_height_sub": "marge moyenne (points faits − annonce) · barre absente : moins de {min} contrats",
        "precision_height_axis": "hauteur du contrat (Capot : sans objet)",
        "precision_height_caption": "Marge moyenne (points faits − annonce) pour chaque hauteur. Une marge qui fond quand l'annonce monte : ils annoncent au plus juste. Négatif : en moyenne, ils chutent à cette hauteur.",
    },
}


class Labels:
    """The plates' texts and number formats in one language.

    Call it with a key and the template's values::

        t = Labels("fr")
        t("who_bar", count=12, detail="…")   # "12 contrats\\n…"
        t.pct(75.6)                          # "75,6 %"

    Attributes:
        lang: The language, one of :data:`LANGS`.
    """

    def __init__(self, lang: str = "en") -> None:
        """Pick the language.

        Args:
            lang: One of :data:`LANGS`.

        Raises:
            ValueError: If the language is not one of :data:`LANGS`.
        """

        if lang not in LANGS:
            raise ValueError(f"Unknown language {lang!r}; expected one of {', '.join(LANGS)}")
        self.lang = lang
        self._texts = TEXTS[lang]

    def __call__(self, key: str, **values: object) -> str:
        """A template, filled.

        Args:
            key: The template's key in :data:`TEXTS`.
            **values: Its placeholders' values.

        Returns:
            The text.
        """

        return self._texts[key].format(**values)

    def num(self, value: float, digits: int = 1) -> str:
        """A number with the language's decimal separator.

        Args:
            value: The number.
            digits: Decimal places.

        Returns:
            ``4.2`` in English, ``4,2`` in French.
        """

        text = f"{value:.{digits}f}"
        return text.replace(".", ",") if self.lang == "fr" else text

    def quartile(self, value: float) -> str:
        """A quartile, one decimal, without a trailing zero decimal.

        Args:
            value: The quartile.

        Returns:
            ``4`` rather than ``4.0``, ``7.6`` kept as is.
        """

        text = self.num(value)
        return text[:-2] if text[-2:] in (".0", ",0") else text

    def pct(self, value: float, digits: int = 1) -> str:
        """A percentage.

        Args:
            value: The percentage, 0 to 100.
            digits: Decimal places.

        Returns:
            ``75.6%`` in English, ``75,6 %`` in French.
        """

        return f"{self.num(value, digits)}{' %' if self.lang == 'fr' else '%'}"

    def signed(self, value: float, digits: int = 1) -> str:
        """A number with its sign spelled out, ``+`` included.

        Args:
            value: The number.
            digits: Decimal places.

        Returns:
            ``+18.6`` or ``-3.0``.
        """

        return f"{'+' if value >= 0 else ''}{self.num(value, digits)}"

    def points(self, value: float, digits: int = 1) -> str:
        """A signed points figure.

        Args:
            value: The points.
            digits: Decimal places.

        Returns:
            ``+18.6 pts``.
        """

        return f"{self.signed(value, digits)} pts"

    def maybe(self, value: float | None, fmt: Callable[[float], str]) -> str:
        """Format a figure, or show :data:`MISSING` when there is none.

        Args:
            value: The figure, or ``None``.
            fmt: How to format it.

        Returns:
            The formatted figure, or :data:`MISSING`.
        """

        return MISSING if value is None else fmt(value)

    def month(self, number: int) -> str:
        """A month's abbreviation.

        Args:
            number: The month, 1 to 12.

        Returns:
            Its abbreviation.
        """

        return MONTHS[self.lang][number - 1]

    def date(self, when: dt.datetime) -> str:
        """A date in the language's usual order.

        Args:
            when: The instant.

        Returns:
            ``2026-09-01`` in English, ``01/09/2026`` in French.
        """

        return when.strftime(self._texts["date_format"])

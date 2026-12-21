"""The plates' texts: both languages complete, numbers in each language's form."""

import datetime as dt
import string

import pytest

from contrai_stats.labels import LANGS, MISSING, MONTHS, TEXTS, Labels


def placeholders(template):
    return {name for _, name, _, _ in string.Formatter().parse(template) if name}


class TestCatalogue:
    def test_every_language_defines_the_same_keys(self):
        assert set(TEXTS) == set(LANGS)
        assert set(TEXTS["fr"]) == set(TEXTS["en"])

    @pytest.mark.parametrize("key", sorted(TEXTS["en"]))
    def test_a_template_takes_the_same_values_in_every_language(self, key):
        assert placeholders(TEXTS["fr"][key]) == placeholders(TEXTS["en"][key])

    @pytest.mark.parametrize("lang", LANGS)
    def test_no_template_is_empty(self, lang):
        assert all(text.strip() for text in TEXTS[lang].values())

    @pytest.mark.parametrize("lang", LANGS)
    def test_twelve_months(self, lang):
        assert len(MONTHS[lang]) == 12


class TestLabels:
    def test_english_is_the_default(self):
        assert Labels().lang == "en"

    def test_an_unknown_language_is_refused(self):
        with pytest.raises(ValueError, match="Unknown language"):
            Labels("de")

    def test_fills_a_template(self):
        assert Labels("en")("who_bar", count=3, detail="x") == "3 contracts\nx"
        assert Labels("fr")("who_bar", count=3, detail="x") == "3 contrats\nx"

    @pytest.mark.parametrize(
        ("lang", "num", "pct", "points"),
        [("en", "4.2", "75.6%", "+18.6 pts"), ("fr", "4,2", "75,6 %", "+18,6 pts")],
    )
    def test_numbers_follow_the_language(self, lang, num, pct, points):
        t = Labels(lang)
        assert t.num(4.21) == num
        assert t.pct(75.6) == pct
        assert t.points(18.6) == points

    def test_signed_spells_out_the_plus_only(self):
        t = Labels("en")
        assert t.signed(3) == "+3.0" and t.signed(-3, 0) == "-3" and t.signed(0, 0) == "+0"

    @pytest.mark.parametrize(
        ("lang", "value", "expected"),
        [("en", 4.0, "4"), ("en", 7.6, "7.6"), ("fr", 3.0, "3"), ("fr", 2.5, "2,5")],
    )
    def test_a_quartile_drops_a_zero_decimal(self, lang, value, expected):
        assert Labels(lang).quartile(value) == expected

    def test_maybe_marks_a_missing_figure(self):
        t = Labels("en")
        assert t.maybe(None, t.num) == MISSING
        assert t.maybe(2, t.num) == "2.0"

    def test_months_and_dates(self):
        when = dt.datetime(2026, 9, 1, tzinfo=dt.UTC)
        assert Labels("en").month(9) == "Sep" and Labels("fr").month(12) == "déc."
        assert Labels("en").date(when) == "2026-09-01"
        assert Labels("fr").date(when) == "01/09/2026"

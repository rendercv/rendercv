from datetime import date as Date

import pytest

from rendercv.renderer.templater.footer_and_top_note import (
    render_footer_template,
    render_top_note_template,
)
from rendercv.renderer.templater.markdown_parser import markdown_to_typst
from rendercv.schema.models.locale.english_locale import EnglishLocale


@pytest.mark.parametrize(
    ("name", "top_note_template", "expected"),
    [
        (
            "John Doe",
            "LAST_UPDATED CURRENT_DATE by NAME",
            "Last updated in Jan 2024 by John Doe",
        ),
        (
            None,
            "LAST_UPDATED CURRENT_DATE by NAME",
            "Last updated in Jan 2024 by",
        ),
        (
            None,
            "NAME -- LAST_UPDATED CURRENT_DATE",
            "Last updated in Jan 2024",
        ),
        (
            "",
            "NAME -- LAST_UPDATED CURRENT_DATE",
            "Last updated in Jan 2024",
        ),
        # DAY placeholders
        (
            "John Doe",
            "NAME - DAY/MONTH/YEAR",
            "John Doe - 1/1/2024",
        ),
    ],
)
def test_render_top_note_template(name, top_note_template, expected):
    result = render_top_note_template(
        top_note_template,
        locale=EnglishLocale(),
        current_date=Date(2024, 1, 1),
        name=name,
        single_date_template="MONTH_ABBREVIATION YEAR",
    )
    assert result == expected


@pytest.mark.parametrize(
    ("name", "footer_template", "expected"),
    [
        (
            "John Doe",
            "NAME - Page PAGE_NUMBER/TOTAL_PAGES - CURRENT_DATE",
            "John Doe - Page TYPST_PAGE_NUMBER/TYPST_TOTAL_PAGES - Jan 2024",
        ),
        (
            None,
            "NAME - Page PAGE_NUMBER/TOTAL_PAGES - CURRENT_DATE",
            "Page TYPST_PAGE_NUMBER/TYPST_TOTAL_PAGES - Jan 2024",
        ),
        (
            "",
            "NAME - Page PAGE_NUMBER/TOTAL_PAGES - CURRENT_DATE",
            "Page TYPST_PAGE_NUMBER/TYPST_TOTAL_PAGES - Jan 2024",
        ),
        (
            "  ",
            "Page PAGE_NUMBER/TOTAL_PAGES | NAME",
            "Page TYPST_PAGE_NUMBER/TYPST_TOTAL_PAGES",
        ),
        # DAY placeholders
        (
            "John Doe",
            "NAME - DAY_IN_TWO_DIGITS/MONTH_IN_TWO_DIGITS/YEAR",
            "John Doe - 01/01/2024",
        ),
    ],
)
def test_render_footer_template(name, footer_template, expected):
    result = render_footer_template(
        footer_template,
        locale=EnglishLocale(),
        current_date=Date(2024, 1, 1),
        name=name,
        single_date_template="MONTH_ABBREVIATION YEAR",
    )
    assert result.replace("context { [", "").replace("] }", "") == expected.replace(
        "TYPST_PAGE_NUMBER", "#str(here().page())"
    ).replace("TYPST_TOTAL_PAGES", "#str(counter(page).final().first())")


@pytest.mark.parametrize("name", [None, "", "  "])
def test_default_footer_without_a_name_keeps_its_emphasis(name):
    result = render_footer_template(
        "*NAME -- PAGE_NUMBER/TOTAL_PAGES*",
        locale=EnglishLocale(),
        current_date=Date(2024, 1, 1),
        name=name,
        single_date_template="MONTH_ABBREVIATION YEAR",
        string_processors=[markdown_to_typst],
    )
    assert (
        result == "context { [#emph[#str(here().page())\\/"
        "#str(counter(page).final().first())]] }"
    )

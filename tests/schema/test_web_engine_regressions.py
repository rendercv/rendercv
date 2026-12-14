import datetime

import pytest

from rendercv.exception import RenderCVUserValidationError, RenderCVValidationError
from rendercv.renderer.templater.model_processor import process_model
from rendercv.renderer.templater.templater import render_full_template
from rendercv.schema.models.cv.entries.bullet import BulletEntry
from rendercv.schema.rendercv_model_builder import (
    build_rendercv_dictionary_and_model,
)

BASE = "cv:\n  name: A\n"


def get_validation_errors(yaml: str) -> list[RenderCVValidationError]:
    """Build invalid YAML and return its user-facing validation errors."""
    with pytest.raises(RenderCVUserValidationError) as exc_info:
        build_rendercv_dictionary_and_model(yaml)
    return exc_info.value.validation_errors


def render_entry_with_template(entry: str, template_name: str, main_column: str) -> str:
    """Render one entry through the public model and Typst template path."""
    yaml = (
        BASE
        + "  sections:\n"
        + "    section:\n"
        + entry
        + "design:\n"
        + "  theme: classic\n"
        + "  templates:\n"
        + f"    {template_name}:\n"
        + f'      main_column: "{main_column}"\n'
    )
    _, model = build_rendercv_dictionary_and_model(yaml)
    return render_full_template(model, "typst")


@pytest.mark.parametrize(
    ("yaml", "location_part"),
    [
        (
            BASE
            + "  sections:\n"
            + "    interests:\n"
            + "      - company: 5\n"
            + "        position: x\n",
            "interests",
        ),
        (
            BASE
            + "  sections:\n"
            + "    '2020':\n"
            + "      - label: 5\n"
            + "        details: x\n",
            "2020",
        ),
        (BASE + "  5: x\n", "5"),
    ],
)
def test_diagnostic_paths_accept_substring_numeric_and_non_string_keys(
    yaml: str, location_part: str
) -> None:
    errors = get_validation_errors(yaml)

    assert any(
        error.schema_location is not None and location_part in error.schema_location
        for error in errors
    )


@pytest.mark.parametrize("design", ["{}", "[]", "1.5"])
def test_missing_or_wrong_shape_design_discriminant_is_a_validation_error(
    design: str,
) -> None:
    errors = get_validation_errors(BASE + f"design: {design}\n")

    assert any(
        error.schema_location == ("design",) and error.type == "union_tag_not_found"
        for error in errors
    )


@pytest.mark.parametrize(
    "yaml",
    [
        "- a\n- b\n",
        "hello\n",
        "5\n",
        BASE + "settings:\n",
        BASE + "settings: x\n",
    ],
)
def test_non_mapping_document_or_settings_is_a_validation_error(yaml: str) -> None:
    errors = get_validation_errors(yaml)

    assert any(error.type == "model_type" for error in errors)


@pytest.mark.parametrize("first_entry", ["5", "false", "1.5", "[a]"])
def test_malformed_first_section_entry_is_a_validation_error(
    first_entry: str,
) -> None:
    yaml = (
        BASE
        + "  sections:\n"
        + "    section:\n"
        + f"      - {first_entry}\n"
        + "      - valid text\n"
    )
    errors = get_validation_errors(yaml)

    assert any(error.type == "rendercv_entry_validation_error" for error in errors)


@pytest.mark.parametrize("year_zero", ["0", "false", "'0000'"])
def test_year_zero_is_a_validation_error(year_zero: str) -> None:
    yaml = (
        BASE
        + "  sections:\n"
        + "    section:\n"
        + "      - title: Title\n"
        + f"        date: {year_zero}\n"
    )
    errors = get_validation_errors(yaml)

    assert any(error.type == "value_error" for error in errors)


def test_non_string_extra_list_in_entry_without_templates_is_processed() -> None:
    yaml = (
        BASE
        + "  sections:\n"
        + "    section:\n"
        + "      - bullet: Entry\n"
        + "        extra: [1, text]\n"
    )
    _, model = build_rendercv_dictionary_and_model(yaml)

    typst = render_full_template(model, "typst")
    processed_model = process_model(model, "typst")
    processed_entry = processed_model.cv.rendercv_sections[0].entries[0]

    assert "Entry" in typst
    assert isinstance(processed_entry, BulletEntry)
    assert processed_entry.model_extra == {"extra": ["1", "text"]}


@pytest.mark.parametrize(
    ("entry", "template_name", "main_column", "literal"),
    [
        (
            "      - label: L\n        details: D\n        url: 0\n",
            "one_line_entry",
            "LABEL DETAILS URL",
            "L D 0",
        ),
        (
            "      - label: L\n        details: D\n        highlights: 5\n",
            "one_line_entry",
            "LABEL DETAILS HIGHLIGHTS",
            "L D 5",
        ),
        (
            "      - label: L\n        details: D\n        authors: [1]\n",
            "one_line_entry",
            "LABEL DETAILS AUTHORS",
            r"L D \[1\]",
        ),
        (
            "      - label: L\n        details: D\n        doi: 10.1000/example\n",
            "one_line_entry",
            "LABEL DETAILS DOI",
            r"L D 10.1000\/example",
        ),
        (
            "      - label: L\n        details: D\n        summary: {nested: value}\n",
            "one_line_entry",
            "LABEL DETAILS SUMMARY",
            "L D {'nested': 'value'}",
        ),
        (
            "      - label: L\n        details: D\n        start_date: 2020-01\n",
            "one_line_entry",
            "LABEL DETAILS START_DATE",
            "L D 2020-01",
        ),
        (
            "      - title: T\n        authors: [A]\n        start_date: 2020-01\n",
            "publication_entry",
            "TITLE AUTHORS START_DATE",
            "T A 2020-01",
        ),
        (
            "      - label: L\n        details: D\n        date: 2020-13\n",
            "one_line_entry",
            "LABEL DETAILS DATE",
            "L D 2020-13",
        ),
        (
            "      - label: L\n        details: D\n        start_date: [bad]\n",
            "one_line_entry",
            "LABEL DETAILS START_DATE",
            r"L D \['bad'\]",
        ),
        (
            "      - label: L\n        details: D\n        end_date: {bad: value}\n",
            "one_line_entry",
            "LABEL DETAILS END_DATE",
            "L D {'bad': 'value'}",
        ),
        (
            "      - label: L\n        details: D\n        extra: true\n",
            "one_line_entry",
            "LABEL DETAILS EXTRA",
            "L D True",
        ),
        (
            "      - label: L\n        details: D\n        extra: {a: b}\n",
            "one_line_entry",
            "LABEL DETAILS EXTRA",
            "L D {'a': 'b'}",
        ),
    ],
)
def test_non_string_and_special_name_extras_render_literal_fallback(
    entry: str,
    template_name: str,
    main_column: str,
    literal: str,
) -> None:
    typst = render_entry_with_template(entry, template_name, main_column)

    assert literal in typst


@pytest.mark.parametrize(
    ("entry", "template_name", "main_column", "processed_literal"),
    [
        (
            (
                "      - title: T\n"
                "        authors: [A]\n"
                "        url: https://example.com/path\n"
            ),
            "publication_entry",
            "TITLE AUTHORS URL",
            r'T A #link("https://example.com/path")[example.com\/path]',
        ),
        (
            "      - name: N\n        highlights: [First, Second]\n",
            "normal_entry",
            "NAME HIGHLIGHTS",
            "N - First\n\n    - Second",
        ),
        (
            "      - title: T\n        authors: [Alice, Bob]\n",
            "publication_entry",
            "TITLE AUTHORS",
            "T Alice, Bob",
        ),
        (
            "      - title: T\n        authors: [A]\n        date: 2020-01\n",
            "publication_entry",
            "TITLE DATE",
            "T Jan 2020",
        ),
        (
            "      - title: T\n        authors: [A]\n        doi: 10.1000/example\n",
            "publication_entry",
            "TITLE DOI",
            r'T #link("https://doi.org/10.1000/example")[10.1000\/example]',
        ),
    ],
)
def test_declared_special_fields_keep_normal_processing(
    entry: str,
    template_name: str,
    main_column: str,
    processed_literal: str,
) -> None:
    typst = render_entry_with_template(entry, template_name, main_column)

    assert processed_literal in typst


@pytest.mark.parametrize(
    ("cv", "author"),
    [("  headline: A\n", ""), ("  name: ''\n", ""), ("  name: '  '\n", "  ")],
)
def test_cv_without_a_name_has_a_clean_footer_and_pdf_title(
    cv: str, author: str
) -> None:
    _, model = build_rendercv_dictionary_and_model("cv:\n" + cv)
    typst = render_full_template(model, "typst")
    assert f'  name: "{author}",\n' in typst
    assert '  title: "CV",\n' in typst
    assert (
        "  footer: context { [#emph[#str(here().page())\\/"
        "#str(counter(page).final().first())]] },\n" in typst
    )


def test_engineeringresumes_theme_shows_no_top_note() -> None:
    _, model = build_rendercv_dictionary_and_model(
        BASE + "design:\n  theme: engineeringresumes\n"
    )
    assert model.design.page.show_top_note is False
    assert "  page-show-top-note: false,\n" in render_full_template(model, "typst")


def entry_running_to_present(current_date: str, start_date: str) -> str:
    """A CV with its own current date and one entry from a start date to present."""
    return (
        BASE
        + "  sections:\n"
        + "    experience:\n"
        + "      - company: A\n"
        + "        position: B\n"
        + f"        start_date: {start_date}\n"
        + "        end_date: present\n"
        + "settings:\n"
        + f"  current_date: {current_date}\n"
    )


def test_entry_after_the_cvs_own_current_date_is_a_validation_error() -> None:
    errors = get_validation_errors(entry_running_to_present("2020-01-01", "2024-01"))

    assert any(
        error.type == "rendercv_start_date_after_end_date"
        and error.schema_location == ("cv", "sections", "experience", "0")
        for error in errors
    )


def test_entry_before_the_cvs_own_current_date_is_valid() -> None:
    _, model = build_rendercv_dictionary_and_model(
        entry_running_to_present("2099-01-01", "2050-01")
    )

    assert model.settings.current_date == datetime.date(2099, 1, 1)

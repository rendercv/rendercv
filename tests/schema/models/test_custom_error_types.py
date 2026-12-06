import pathlib
from typing import Any, cast

import pydantic_core
import pytest

from rendercv.exception import RenderCVUserValidationError, RenderCVValidationError
from rendercv.schema.models.custom_error_types import CustomPydanticErrorTypes
from rendercv.schema.models.cv.section import get_entry_type_name_and_section_model
from rendercv.schema.rendercv_model_builder import (
    build_rendercv_dictionary_and_model,
)

BASE = "cv:\n  name: A\n"


def get_public_errors(
    yaml: str, *, input_file_path: pathlib.Path | None = None
) -> list[RenderCVValidationError]:
    """Return errors emitted by the public YAML-to-model validation path."""
    with pytest.raises(RenderCVUserValidationError) as exc_info:
        build_rendercv_dictionary_and_model(yaml, input_file_path=input_file_path)
    return exc_info.value.validation_errors


def assert_public_error(
    yaml: str,
    error_type: CustomPydanticErrorTypes,
    context: dict[str, Any],
    *,
    input_file_path: pathlib.Path | None = None,
) -> None:
    errors = get_public_errors(yaml, input_file_path=input_file_path)
    matches = [error for error in errors if error.type == error_type.value]

    assert len(matches) == 1
    assert matches[0].context == context


@pytest.mark.parametrize(
    ("yaml", "error_type", "context"),
    [
        (
            "cv: [",
            CustomPydanticErrorTypes.invalid_yaml,
            {"parser_message": "while parsing a flow node."},
        ),
        (
            BASE
            + "design:\n"
            + "  theme: classic\n"
            + "  page:\n"
            + "    top_margin: bad\n",
            CustomPydanticErrorTypes.typst_dimension_invalid,
            {"units": "cm, in, pt, mm, em"},
        ),
        (
            BASE
            + "  sections:\n"
            + "    section:\n"
            + "      - label: 5\n"
            + "        details: ok\n",
            CustomPydanticErrorTypes.entry_validation,
            {"entry_type_name": "OneLineEntry"},
        ),
        (
            BASE + "  sections:\n    section:\n      - {}\n",
            CustomPydanticErrorTypes.section_entry_type_not_detected,
            {},
        ),
        (
            BASE + "  sections:\n    section: not-a-list\n",
            CustomPydanticErrorTypes.section_not_a_list,
            {},
        ),
        (
            BASE
            + "  sections:\n"
            + "    section:\n"
            + "      - name: Entry\n"
            + "        start_date: invalid\n",
            CustomPydanticErrorTypes.date_invalid,
            {},
        ),
        (
            BASE
            + "  sections:\n"
            + "    section:\n"
            + "      - name: Entry\n"
            + "        start_date: 2024\n"
            + "        end_date: 2023\n",
            CustomPydanticErrorTypes.start_date_after_end_date,
            {"start_date": 2024, "end_date": 2023},
        ),
    ],
)
def test_public_custom_error_types(
    yaml: str,
    error_type: CustomPydanticErrorTypes,
    context: dict[str, Any],
) -> None:
    assert_public_error(yaml, error_type, context)


@pytest.mark.parametrize(
    ("network", "username", "error_type"),
    [
        ("Mastodon", "invalid", CustomPydanticErrorTypes.mastodon_username_invalid),
        (
            "StackOverflow",
            "invalid",
            CustomPydanticErrorTypes.stackoverflow_username_invalid,
        ),
        (
            "YouTube",
            "@invalid",
            CustomPydanticErrorTypes.youtube_username_starts_with_at,
        ),
        ("ORCID", "invalid", CustomPydanticErrorTypes.orcid_username_invalid),
        ("IMDB", "invalid", CustomPydanticErrorTypes.imdb_username_invalid),
        ("Bluesky", "invalid", CustomPydanticErrorTypes.bluesky_username_invalid),
        ("WhatsApp", "invalid", CustomPydanticErrorTypes.whatsapp_username_invalid),
        ("Reddit", "x", CustomPydanticErrorTypes.reddit_username_invalid),
    ],
)
def test_public_social_network_error_types(
    network: str,
    username: str,
    error_type: CustomPydanticErrorTypes,
) -> None:
    yaml = (
        BASE
        + "  social_networks:\n"
        + f"    - network: {network}\n"
        + f"      username: '{username}'\n"
    )

    assert_public_error(yaml, error_type, {})


@pytest.mark.parametrize(
    ("value", "error_type"),
    [
        ({}, CustomPydanticErrorTypes.entry_type_not_detected),
        (None, CustomPydanticErrorTypes.entry_is_none),
        (5, CustomPydanticErrorTypes.entry_not_a_mapping_or_string),
    ],
)
def test_internally_caught_section_error_types_at_helper_boundary(
    value: object,
    error_type: CustomPydanticErrorTypes,
) -> None:
    with pytest.raises(pydantic_core.PydanticCustomError) as exc_info:
        get_entry_type_name_and_section_model(cast(Any, value))

    assert exc_info.value.type == error_type.value
    assert exc_info.value.context is None


@pytest.mark.parametrize(
    ("case", "error_type", "context"),
    [
        (
            "invalid_name",
            CustomPydanticErrorTypes.custom_theme_name_invalid,
            {"theme_name": "Bad-Name"},
        ),
        (
            "missing_folder",
            CustomPydanticErrorTypes.custom_theme_folder_not_found,
            {"custom_theme_folder": "missingtheme", "theme_name": "missingtheme"},
        ),
        (
            "no_templates",
            CustomPydanticErrorTypes.custom_theme_has_no_templates,
            {"custom_theme_folder": "notemplates", "theme_name": "notemplates"},
        ),
        (
            "syntax_error",
            CustomPydanticErrorTypes.custom_theme_init_syntax_error,
            {"theme_name": "syntaxtheme"},
        ),
        (
            "import_error",
            CustomPydanticErrorTypes.custom_theme_init_import_error,
            {"theme_name": "importtheme"},
        ),
    ],
)
def test_public_custom_theme_error_types(
    tmp_path: pathlib.Path,
    case: str,
    error_type: CustomPydanticErrorTypes,
    context: dict[str, Any],
) -> None:
    theme_name = str(context["theme_name"])
    theme_folder = tmp_path / theme_name
    if case in ("no_templates", "syntax_error", "import_error"):
        theme_folder.mkdir()
    if case in ("syntax_error", "import_error"):
        (theme_folder / "template.j2.typ").write_text("", encoding="utf-8")
        init_source = (
            "not valid python"
            if case == "syntax_error"
            else "import module_that_does_not_exist_for_rendercv_test"
        )
        (theme_folder / "__init__.py").write_text(init_source, encoding="utf-8")

    assert_public_error(
        BASE + f"design:\n  theme: {theme_name}\n",
        error_type,
        context,
        input_file_path=tmp_path / "cv.yaml",
    )


@pytest.mark.parametrize(
    ("case", "error_type", "context"),
    [
        (
            "missing.png",
            CustomPydanticErrorTypes.file_not_found,
            {"file_path": "missing.png"},
        ),
        (
            "directory",
            CustomPydanticErrorTypes.path_not_a_file,
            {"path": "directory"},
        ),
    ],
)
def test_public_path_error_types(
    tmp_path: pathlib.Path,
    case: str,
    error_type: CustomPydanticErrorTypes,
    context: dict[str, Any],
) -> None:
    if case == "directory":
        (tmp_path / case).mkdir()

    assert_public_error(
        BASE + f"  photo: {case}\n",
        error_type,
        context,
        input_file_path=tmp_path / "cv.yaml",
    )


def test_every_non_deprecated_type_has_a_behavioral_case() -> None:
    behaviorally_tested = {
        CustomPydanticErrorTypes.invalid_yaml,
        CustomPydanticErrorTypes.typst_dimension_invalid,
        CustomPydanticErrorTypes.file_not_found,
        CustomPydanticErrorTypes.path_not_a_file,
        CustomPydanticErrorTypes.custom_theme_name_invalid,
        CustomPydanticErrorTypes.custom_theme_folder_not_found,
        CustomPydanticErrorTypes.custom_theme_has_no_templates,
        CustomPydanticErrorTypes.custom_theme_init_syntax_error,
        CustomPydanticErrorTypes.custom_theme_init_import_error,
        CustomPydanticErrorTypes.entry_validation,
        CustomPydanticErrorTypes.entry_type_not_detected,
        CustomPydanticErrorTypes.entry_is_none,
        CustomPydanticErrorTypes.entry_not_a_mapping_or_string,
        CustomPydanticErrorTypes.section_entry_type_not_detected,
        CustomPydanticErrorTypes.section_not_a_list,
        CustomPydanticErrorTypes.mastodon_username_invalid,
        CustomPydanticErrorTypes.stackoverflow_username_invalid,
        CustomPydanticErrorTypes.youtube_username_starts_with_at,
        CustomPydanticErrorTypes.orcid_username_invalid,
        CustomPydanticErrorTypes.imdb_username_invalid,
        CustomPydanticErrorTypes.bluesky_username_invalid,
        CustomPydanticErrorTypes.whatsapp_username_invalid,
        CustomPydanticErrorTypes.reddit_username_invalid,
        CustomPydanticErrorTypes.date_invalid,
        CustomPydanticErrorTypes.start_date_after_end_date,
    }

    assert behaviorally_tested == set(CustomPydanticErrorTypes) - {
        CustomPydanticErrorTypes.other
    }


def test_deprecated_catch_all_has_no_raise_site() -> None:
    schema_root = pathlib.Path(__file__).parents[3] / "src" / "rendercv" / "schema"
    source = "\n".join(
        path.read_text(encoding="utf-8") for path in schema_root.rglob("*.py")
    )

    assert "CustomPydanticErrorTypes.other.value" not in source

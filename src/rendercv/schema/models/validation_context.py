import pathlib
from dataclasses import dataclass
from datetime import date as Date
from typing import Any, Literal, cast

import pydantic


@dataclass
class ValidationContext:
    input_file_path: pathlib.Path | None = None
    current_date: Any = None


# What `Settings.current_date` takes, to read the raw value in the context as it does.
current_date_adapter: pydantic.TypeAdapter[Date | Literal["today"]] = (
    pydantic.TypeAdapter(Date | Literal["today"])
)


def get_input_file_path(info: pydantic.ValidationInfo) -> pathlib.Path | None:
    """Extract input file path from validation context.

    Why:
        Relative paths in YAML (like photo references) must resolve relative
        to the input file's directory. Validators access this path via context
        to compute absolute paths during validation.

    Args:
        info: Pydantic validation info containing context.

    Returns:
        Input file path if available, otherwise None.
    """
    if isinstance(info.context, dict):
        context = cast(ValidationContext, info.context["context"])
        if context.input_file_path:
            return context.input_file_path
    return None


def get_current_date(info: pydantic.ValidationInfo) -> Date:
    """Extract current date from validation context or default to today.

    Why:
        Date calculations (like months of experience) must use consistent
        reference dates. Users can override via settings.current_date for
        reproducible builds, otherwise defaults to today. The context holds the
        raw value of settings.current_date, which YAML gives as text, so it is
        read as `Settings.current_date` reads it: entries are checked against the
        same date the CV is rendered with. The ``"today"`` keyword is resolved to
        the actual current date. Invalid values fall back to today so the
        Settings model can report the error properly.

    Args:
        info: Pydantic validation info containing context.

    Returns:
        Current date from context or Date.today().
    """
    if isinstance(info.context, dict):
        context = cast(ValidationContext, info.context["context"])
        try:
            current_date = current_date_adapter.validate_python(context.current_date)
        except pydantic.ValidationError:
            return Date.today()
        if isinstance(current_date, Date):
            return current_date
    return Date.today()

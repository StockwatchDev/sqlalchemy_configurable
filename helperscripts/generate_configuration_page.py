"""Generate the tables of options in docs/docs/3-Configuration.md from the config classes.

The text outside the markers in that file is written by hand; the part between the markers is generated from the
fields, types, defaults and docstrings of the classes, so that it cannot differ from the code. After changing an
option, run 'python helperscripts/generate_configuration_page.py'; the test in tests/test_docs.py fails if you forget.
"""

import dataclasses
import inspect
import json
import re
import sys
import textwrap
import types
import typing
from pathlib import Path
from typing import Any

from application_settings import Secret
from attributes_doc import get_doc

from sqlalchemy_configurable import SQLAlchemyConfigSection

PAGE = Path(__file__).parent.parent / "docs" / "docs" / "3-Configuration.md"
BEGIN = "<!-- BEGIN GENERATED OPTIONS (helperscripts/generate_configuration_page.py) -->"
END = "<!-- END GENERATED OPTIONS -->"
TABLE_NAME = "sqlalchemy_config"  # the name of the field of SQLAlchemyConfigSection in the examples


def _text(doc: str) -> str:
    """Docstring text for a table cell or paragraph: single line, safe for Markdown tables and no HTML."""
    text = " ".join(doc.split())
    return text.replace("|", "\\|").replace("<", "&lt;").replace(">", "&gt;")


def _description(cls: type, name: str) -> str:
    """The docstring of a field, without its final sentence 'Default: ...', which the Default column has."""
    doc = get_doc(cls, name)
    assert doc, f"{cls.__name__}.{name} has no docstring"
    return _text(re.sub(r"\s*Default: .*$", "", " ".join(doc.split())))


def _type_text(annotation: Any) -> str:
    """The type of a field in the terms of a config file."""
    origin = typing.get_origin(annotation)
    args = typing.get_args(annotation)
    # 'X | None' has the origin typing.Union as of Python 3.14, and types.UnionType before that
    if origin in (typing.Union, types.UnionType):  # pylint: disable=consider-alternative-union-syntax
        return " \\| ".join(_type_text(arg) for arg in args if arg is not types.NoneType)
    if origin is typing.Literal:
        return " \\| ".join(json.dumps(arg) for arg in args)
    if origin is Secret:
        return f"{_type_text(args[0])} (secret)"
    if origin is list:
        return f"list[{_type_text(args[0])}]"
    if origin is dict:
        return f"table of {_type_text(args[0])} = {_type_text(args[1])}"
    return "any" if annotation is Any else str(annotation.__name__)


def _default_text(field: dataclasses.Field[Any]) -> str:
    """The default as it is written in a TOML file; TOML cannot express None."""
    value = field.default if field.default_factory is dataclasses.MISSING else field.default_factory()
    if value is None:
        return "not set"
    # for the defaults that there are (strings, numbers, empty tables), JSON and TOML look the same
    return f"`{json.dumps(value)}`"


def _table(cls: type) -> list[str]:
    hints = typing.get_type_hints(cls)
    lines = ["| **Option** | **Type** | **Default** | **Description** |", "| --- | --- | --- | --- |"]
    lines += [
        f"| {field.name} | {_type_text(hints[field.name])} | {_default_text(field)} | {_description(cls, field.name)} |"
        for field in dataclasses.fields(cls)
    ]
    return lines


def render() -> str:
    """The generated part of the page."""
    hints = typing.get_type_hints(SQLAlchemyConfigSection)
    lines: list[str] = []
    for field in dataclasses.fields(SQLAlchemyConfigSection):
        section = hints[field.name]
        lines += [f"## The {field.name} section ##", "", f"TOML table: `[{TABLE_NAME}.{field.name}]`", ""]
        doc = _text(inspect.cleandoc(section.__doc__ or ""))
        lines += [textwrap.fill(doc, 119, break_long_words=False, break_on_hyphens=False), ""]
        lines += _table(section) + [""]
    return "\n".join(lines).rstrip() + "\n"


def update(page_text: str) -> str:
    """The text of the page with the generated part replaced by a new one."""
    before, rest = page_text.split(BEGIN, 1)
    _, after = rest.split(END, 1)
    return f"{before}{BEGIN}\n\n{render()}\n{END}{after}"


if __name__ == "__main__":
    current = PAGE.read_text(encoding="utf-8")
    new = update(current)
    if "--check" in sys.argv:
        sys.exit(
            0 if new == current else f"{PAGE} is out of date; run python helperscripts/generate_configuration_page.py"
        )
    PAGE.write_text(new, encoding="utf-8", newline="\n")

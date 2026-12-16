"""Tests that the generated part of the documentation is up to date."""

import importlib.util
from pathlib import Path
from types import ModuleType

import pytest

HELPERSCRIPTS = Path(__file__).parent.parent / "helperscripts"
PAGE = Path(__file__).parent.parent / "docs" / "docs" / "3-Configuration.md"

# the source distribution has the tests, but neither the script nor the page, so these cannot run there
pytestmark = pytest.mark.skipif(
    not (HELPERSCRIPTS.is_dir() and PAGE.is_file()), reason="the docs and the helperscripts are not in this tree"
)


def load_generator() -> ModuleType:
    """The generator is a script in the helperscripts folder, not a module of the package."""
    spec = importlib.util.spec_from_file_location(
        "generate_configuration_page", HELPERSCRIPTS / "generate_configuration_page.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_options_page_is_up_to_date() -> None:
    """The tables of options are generated from the code; if this fails, run
    'python helperscripts/generate_configuration_page.py'."""
    generator = load_generator()
    current = generator.PAGE.read_text(encoding="utf-8")
    assert generator.update(current) == current


def test_every_option_is_in_the_page() -> None:
    """Each section, with its options, ends up in the page; a few spot checks of what a reader looks for."""
    page = load_generator().PAGE.read_text(encoding="utf-8")
    for expected in (
        "TOML table: `[sqlalchemy_config.url]`",
        "TOML table: `[sqlalchemy_config.engine]`",
        "| url | str (secret) | not set |",
        '| drivername | str | `""` |',
        "| password | str (secret) | not set |",
        "| port | int | `0` |",
        "| query | table of str = str \\| list[str] | `{}` |",
        "| pool_size | int | not set |",
        '| isolation_level | "SERIALIZABLE" \\| "REPEATABLE READ" \\|',
        "| connect_args | table of str = any | `{}` |",
    ):
        assert expected in page
    assert "Default:" not in page  # that is what the column is for

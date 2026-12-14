"""Tests that run the code in the README and load its config files and those of the docs, so that they keep working."""

import os
import re
import subprocess
import sys
import tomllib
from inspect import signature
from pathlib import Path

import pytest

from sqlalchemy_configurable import SQLAlchemyEngineConfigSection, SQLAlchemyURLConfigSection

ROOT = Path(__file__).parent.parent
README = ROOT / "README.md"
# not in the source distribution
USAGE_PAGE = ROOT / "docs" / "docs" / "2-Basic_usage.md"


def code_blocks(page: Path, language: str) -> list[str]:
    """The fenced code blocks of a Markdown page in this language; none if the page is not there."""
    text = page.read_text(encoding="utf-8") if page.is_file() else ""
    return re.findall(rf"```{language}\n(.*?)```", text, re.DOTALL)


CONFIGS = code_blocks(README, "toml")
SNIPPETS = code_blocks(README, "python")
USAGE_CONFIGS = code_blocks(USAGE_PAGE, "toml")


def unknown_options(config: str) -> list[str]:
    """The options of a config file that the sections do not have, which loading it silently ignores."""
    # shortcut: needed while application_settings ignores unknown keys (0.6); re-check when 0.7 is the floor
    sections = {"url": SQLAlchemyURLConfigSection, "engine": SQLAlchemyEngineConfigSection}
    return [
        f"{table}.{option}"
        for table, options in tomllib.loads(config).get("sqlalchemy_config", {}).items()
        for option in options
        if table not in sections or option not in signature(sections[table]).parameters
    ]


def run(folder: Path, config: str, *args: str, **variables: str) -> str:
    """Run Python with this config file in an own folder, and return what it prints."""
    (folder / "config.toml").write_text(config, encoding="utf-8")
    env = {key: value for key, value in os.environ.items() if key != "DATABASE_URL"} | variables
    command = [sys.executable, *args, "-c", "config.toml"]
    result = subprocess.run(command, capture_output=True, text=True, check=False, timeout=120, cwd=folder, env=env)
    assert result.returncode == 0, result.stderr
    return result.stdout


def test_readme_has_the_snippets() -> None:
    """So that the tests below do not pass by finding nothing."""
    assert len(SNIPPETS) == 2
    assert len(CONFIGS) == 3
    assert "query" in CONFIGS[0] and "connect_args" in CONFIGS[0]
    assert "\nurl = " in CONFIGS[1]


@pytest.mark.skipif(not USAGE_PAGE.is_file(), reason="the docs are not in this tree")
def test_usage_page_has_the_configs() -> None:
    """As above, for the page of the docs."""
    assert len(USAGE_CONFIGS) == 2


@pytest.mark.parametrize("config", CONFIGS + USAGE_CONFIGS)
def test_every_config_is_valid(config: str, tmp_path: Path) -> None:
    """Each config file of the README and the usage page has existing options only and can be shown; the server is not
    there, but showing does not connect."""
    assert not unknown_options(config)
    (tmp_path / "secrets").mkdir()
    (tmp_path / "secrets" / "db_password").write_text("hunter2", encoding="utf-8")
    printed = run(tmp_path, config, "-m", "sqlalchemy_configurable", DB_PASSWORD="hunter2", DATABASE_URL="sqlite://")
    assert printed.startswith("url = ")


@pytest.mark.parametrize("config", CONFIGS[:2], ids=["parts", "url_string"])
@pytest.mark.parametrize("snippet", SNIPPETS, ids=["standalone", "own_config"])
def test_snippet_queries_the_database(snippet: str, config: str, tmp_path: Path) -> None:
    """Each snippet is run as an application, with the SQLite config files of the README."""
    (tmp_path / "app.py").write_text(snippet, encoding="utf-8")
    assert run(tmp_path, config, "app.py").strip() == "1"
    assert (tmp_path / "app.db").is_file()

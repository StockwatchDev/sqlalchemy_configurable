"""Tests that run the code in the README, so that it keeps working."""

import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

README = (Path(__file__).parent.parent / "README.md").read_text(encoding="utf-8")


def code_blocks(language: str) -> list[str]:
    """The fenced code blocks of the README in this language."""
    return re.findall(rf"```{language}\n(.*?)```", README, re.DOTALL)


CONFIGS = code_blocks("toml")
SNIPPETS = code_blocks("python")


def run(folder: Path, config: str, *args: str) -> str:
    """Run Python with this config file in an own folder, and return what it prints."""
    (folder / "config.toml").write_text(config, encoding="utf-8")
    env = {key: value for key, value in os.environ.items() if key != "DATABASE_URL"}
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


@pytest.mark.parametrize("config", CONFIGS, ids=["parts", "url_string", "server"])
def test_every_config_is_valid(config: str, tmp_path: Path) -> None:
    """Each config file of the README can be shown; the server is not there, but showing does not connect."""
    (tmp_path / "secrets").mkdir()
    (tmp_path / "secrets" / "db_password").write_text("hunter2", encoding="utf-8")
    assert run(tmp_path, config, "-m", "sqlalchemy_configurable").startswith("url = ")


@pytest.mark.parametrize("config", CONFIGS[:2], ids=["parts", "url_string"])
@pytest.mark.parametrize("snippet", SNIPPETS, ids=["standalone", "own_config"])
def test_snippet_queries_the_database(snippet: str, config: str, tmp_path: Path) -> None:
    """Each snippet is run as an application, with the SQLite config files of the README."""
    (tmp_path / "app.py").write_text(snippet, encoding="utf-8")
    assert run(tmp_path, config, "app.py").strip() == "1"
    assert (tmp_path / "app.db").is_file()

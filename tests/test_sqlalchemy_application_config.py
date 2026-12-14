"""Tests for using sqlalchemy-configurable with only a config file."""

import os
import subprocess
import sys
from pathlib import Path

import pytest
from sqlalchemy import text

from sqlalchemy_configurable import engine_from_cli, print_config_from_cli

CONFIG = """
[sqlalchemy_config.url]
drivername = "sqlite"
database = "{database}"
"""

SECRETS = """
[sqlalchemy_config.url]
drivername = "mssql+pyodbc"
username = "app"
password = "hunter2"
host = "db.local"
database = "appdb"

[sqlalchemy_config.url.query]
odbc_connect = "PWD=hunter2"

[sqlalchemy_config.engine]
pool_size = 3

[sqlalchemy_config.engine.connect_args]
token = "hunter2"
"""


def write_config(folder: Path, content: str) -> str:
    """Write a config file and return its path"""
    path = folder / "config.toml"
    path.write_text(content, encoding="utf-8")
    return str(path)


def run_module(*args: str, home: Path | None = None) -> subprocess.CompletedProcess[str]:
    """Run 'python -m sqlalchemy_configurable' with these arguments"""
    env = dict(os.environ)
    if home is not None:
        env |= {"HOME": str(home), "USERPROFILE": str(home)}
    command = [sys.executable, "-m", "sqlalchemy_configurable", *args]
    return subprocess.run(command, capture_output=True, text=True, check=False, timeout=60, env=env)


def test_engine_from_config_file(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The engine follows the file, also when called a second time with another file; keyword arguments are passed on."""
    for name in ("first.db", "second.db"):
        config = write_config(tmp_path, CONFIG.format(database=(tmp_path / name).as_posix()))
        monkeypatch.setattr(sys, "argv", ["x", "-c", config])
        engine = engine_from_cli(echo=True)
        with engine.connect() as connection:
            assert connection.execute(text("select 1")).scalar() == 1
        engine.dispose()
        assert engine.echo is True
        assert (tmp_path / name).is_file()


def test_help_is_left_to_the_application(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """engine_from_cli reads only '-c': '--help' is for the program that uses it, and must not stop it here."""
    config = write_config(tmp_path, CONFIG.format(database=""))
    monkeypatch.setattr(sys, "argv", ["x", "--help", "-c", config])
    engine_from_cli().dispose()


def test_python_m_help() -> None:
    """The command itself does have help."""
    result = run_module("--help")
    assert result.returncode == 0, result.stderr
    assert "--config_filepath" in result.stdout


def test_print_config(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """The URL and the engine arguments are printed, without any of the values that may hold a secret."""
    monkeypatch.setattr(sys, "argv", ["x", "-c", write_config(tmp_path, SECRETS)])
    print_config_from_cli()
    assert capsys.readouterr().out.splitlines() == [
        "url = mssql+pyodbc://app:***@db.local/appdb?odbc_connect=***",
        "pool_size = 3",
        "connect_args = {'token': '***'}",
    ]


def test_print_url_string(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """A secret in the query of the URL string is masked too."""
    content = '[sqlalchemy_config.url]\nurl = "postgresql://app:hunter2@db.local/appdb?password=hunter2"\n'
    monkeypatch.setattr(sys, "argv", ["x", "-c", write_config(tmp_path, content)])
    print_config_from_cli()
    assert capsys.readouterr().out.splitlines() == ["url = postgresql://app:***@db.local/appdb?password=***"]


def test_config_file_that_is_asked_for_must_exist(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """A mistyped path would otherwise give a confusing message about a missing database."""
    monkeypatch.setattr(sys, "argv", ["x", "-c", str(tmp_path / "typo.toml")])
    with pytest.raises(FileNotFoundError, match="typo.toml"):
        engine_from_cli()
    with pytest.raises(SystemExit, match="config file not found"):
        print_config_from_cli()


def test_python_m(tmp_path: Path) -> None:
    """'python -m sqlalchemy_configurable -c <file>' prints the config."""
    result = run_module("-c", write_config(tmp_path, CONFIG.format(database="app.db")))
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == ["url = sqlite:///app.db"]


def test_python_m_without_config_file(tmp_path: Path) -> None:
    """There is no default database. An empty home, so that a default config file of whoever runs this is not found."""
    result = run_module(home=tmp_path)
    assert result.returncode == 1
    assert "no database is configured" in result.stderr


def test_python_m_shows_warnings(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The command is for checking a config file, so what application_settings warns about must be shown."""
    monkeypatch.setenv("DB_PASSWORD", "hunter2")
    content = '[sqlalchemy_config.url]\nurl = "postgresql://app:${env:DB_PASSWORD}@db.local/appdb"\n'
    result = run_module("-c", write_config(tmp_path, content))
    assert result.returncode == 0, result.stderr
    assert "a reference must be the whole value" in result.stderr
    assert "hunter2" not in result.stderr + result.stdout


@pytest.mark.parametrize(
    "content",
    [
        '[sqlalchemy_config.url]\ndrivername = "sqlite"\npassword = "hunter2"\nport = -1\n',
        '[sqlalchemy_config.url]\nurl = "postgresql://app:hunter2@XY@db.local/appdb"\n',
        '[sqlalchemy_config.url]\ndrivername = "sqlite"\npassword = hunter2\n',  # not quoted, so not TOML
    ],
)
def test_python_m_with_invalid_config(content: str, tmp_path: Path) -> None:
    """The exit code says that it failed, with a message and neither a traceback nor the password."""
    result = run_module("-c", write_config(tmp_path, content))
    assert result.returncode == 1
    assert "invalid configuration" in result.stderr
    assert "Traceback" not in result.stderr
    assert "hunter2" not in result.stderr + result.stdout

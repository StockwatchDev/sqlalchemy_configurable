"""Tests for the SQLAlchemyConfigSection: from a config file to a database engine."""

import asyncio
from importlib.metadata import version as get_installed_version
from pathlib import Path
from typing import Any

import application_settings
import pytest
from application_settings import ConfigBase, Secret, SecretsError, dataclass
from packaging.version import parse
from sqlalchemy import text

from sqlalchemy_configurable import (
    SQLAlchemyConfigSection,
    SQLAlchemyEngineConfigSection,
    SQLAlchemyURLConfigSection,
)


def load(folder: Path, content: str) -> SQLAlchemyConfigSection:
    """Write a config file, load it and return the section"""
    config_file = folder / "config.toml"
    config_file.write_text(content, encoding="utf-8")

    # a class of its own for each call, because a loaded config stays loaded
    @dataclass(frozen=True)
    class ExampleConfig(ConfigBase):
        """Config for this test"""

        sqlalchemy_config: SQLAlchemyConfigSection = SQLAlchemyConfigSection()

    ExampleConfig.set_filepath(config_file, load=True)
    return ExampleConfig.get().sqlalchemy_config


def query_one(section: SQLAlchemyConfigSection, **kwargs: Any) -> Any:
    """Create an engine and run a query with it."""
    engine = section.create_engine(**kwargs)
    with engine.connect() as connection:
        result = connection.execute(text("select 1")).scalar()
    engine.dispose()
    return result


def test_load_and_query(tmp_path: Path) -> None:
    """The way that the config file is meant to be written."""
    database = (tmp_path / "test.db").as_posix()
    section = load(
        tmp_path,
        f"""
[sqlalchemy_config.url]
drivername = "sqlite"
database = "{database}"

[sqlalchemy_config.engine]
pool_size = 2

[sqlalchemy_config.engine.connect_args]
timeout = 3
""",
    )
    assert section.as_url().database == database
    assert section.as_engine_kwargs() == {"pool_size": 2, "connect_args": {"timeout": 3}}
    assert query_one(section) == 1
    assert (tmp_path / "test.db").is_file()


def test_no_database_configured() -> None:
    """The defaults give no engine."""
    with pytest.raises(ValueError, match="no database is configured"):
        SQLAlchemyConfigSection().create_engine()


def test_arguments_are_added_to_the_config(monkeypatch: pytest.MonkeyPatch) -> None:
    """Arguments that are given in code win over the file, but connect_args are merged: giving an object there must not
    drop what the file sets."""
    received: dict[str, Any] = {}
    monkeypatch.setattr("sqlalchemy_configurable.config.create_engine", lambda url, **kwargs: received.update(kwargs))
    section = SQLAlchemyConfigSection(
        url=SQLAlchemyURLConfigSection(drivername="sqlite"),
        engine=SQLAlchemyEngineConfigSection(echo=True, pool_recycle=5, connect_args={"timeout": 3, "uri": False}),
    )
    marker = object()
    section.create_engine(echo=False, hide_parameters=True, connect_args={"uri": True, "factory": marker})
    assert received == {
        "echo": False,
        "pool_recycle": 5,
        "hide_parameters": True,
        "connect_args": {"timeout": 3, "uri": True, "factory": marker},
    }


def test_async_engine() -> None:
    """With an async driver, the same config gives an AsyncEngine."""
    section = SQLAlchemyConfigSection(url=SQLAlchemyURLConfigSection(drivername="sqlite+aiosqlite"))

    async def query() -> Any:
        engine = section.create_async_engine(echo=False)
        async with engine.connect() as connection:
            result = (await connection.execute(text("select 1"))).scalar()
        await engine.dispose()
        return result

    assert asyncio.run(query()) == 1


def test_references(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Values can come from environment variables and from files with secrets, also in query and connect_args."""
    (tmp_path / "secrets").mkdir()
    (tmp_path / "secrets" / "db_password").write_text("hunter2\n", encoding="utf-8")
    monkeypatch.setenv("DB_USER", "app")
    monkeypatch.setenv("DB_OPTION", "from_env")
    section = load(
        tmp_path,
        """
[application_config]
secrets_dir = "secrets"

[sqlalchemy_config.url]
drivername = "postgresql"
username = "${env:DB_USER}"
password = "${secret:db_password}"

[sqlalchemy_config.url.query]
option = "${env:DB_OPTION}"

[sqlalchemy_config.engine.connect_args]
application_name = "${env:DB_OPTION}"
""",
    )
    url = section.as_url()
    assert (url.username, url.password, url.query["option"]) == ("app", "hunter2", "from_env")
    assert section.as_engine_kwargs()["connect_args"] == {"application_name": "from_env"}
    assert "hunter2" not in f"{section!r} {url}"


def test_url_from_environment(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The usual DATABASE_URL, which strict mode accepts because it is a reference."""
    monkeypatch.setenv("DATABASE_URL", "sqlite://")
    section = load(
        tmp_path,
        """
[application_config]
strict_mode = true

[sqlalchemy_config.url]
url = "${env:DATABASE_URL}"
""",
    )
    assert query_one(section) == 1


@pytest.mark.parametrize(
    "line",
    [
        'password = "hunter2"\ndrivername = "postgresql"',
        'url = "postgresql://app:hunter2@db.local/appdb"',
    ],
)
def test_literal_secret_is_refused_in_strict_mode(line: str, tmp_path: Path) -> None:
    """A secret in the config file itself is a mistake, which the message names without showing it."""
    with pytest.raises(SecretsError, match=r"sqlalchemy_config\.url\.(password|url)") as error_info:
        load(tmp_path, f"[application_config]\nstrict_mode = true\n\n[sqlalchemy_config.url]\n{line}\n")
    assert "hunter2" not in str(error_info.value)


@pytest.mark.skipif(
    parse(get_installed_version("application_settings")).release < (0, 7),
    reason="application_settings before 0.7 silently ignores unknown parameters. TODO: require >=0.7, drop this skip",
)
def test_typo_in_file_is_refused_in_strict_mode(tmp_path: Path) -> None:
    """A misspelled parameter would be silently ignored, so strict mode must refuse the file."""
    # does not exist before 0.7, so it cannot be imported by name at the top; TODO: do that when 0.7 is required
    unknown_parameter_error = getattr(application_settings, "UnknownParameterError")

    with pytest.raises(unknown_parameter_error, match=r"sqlalchemy_config\.engine\.pool_sise"):
        load(tmp_path, "[application_config]\nstrict_mode = true\n\n[sqlalchemy_config.engine]\npool_sise = 2\n")


def test_password_is_masked_when_printed() -> None:
    """Also for the combined section."""
    section = SQLAlchemyConfigSection(
        url=SQLAlchemyURLConfigSection(drivername="postgresql", username="a", password=Secret("hunter2"))
    )
    assert "hunter2" not in repr(section)

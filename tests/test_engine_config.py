"""Tests for the SQLAlchemyEngineConfigSection: how the configured values become arguments of create_engine."""

from pathlib import Path
from typing import Any

import pytest
from application_settings import ConfigBase, ValidationError, dataclass
from sqlalchemy import create_engine, text

from sqlalchemy_configurable import SQLAlchemyEngineConfigSection

ALL_OPTIONS: dict[str, Any] = {
    "echo": True,
    "echo_pool": True,
    "pool_size": 2,
    "max_overflow": 3,
    "pool_timeout": 1.5,
    "pool_recycle": 3600,
    "pool_pre_ping": True,
    "pool_use_lifo": True,
    "isolation_level": "SERIALIZABLE",
    "connect_args": {"timeout": 2.5},
}


def test_nothing_set_passes_nothing_on() -> None:
    """SQLAlchemy's own defaults apply."""
    assert not SQLAlchemyEngineConfigSection().as_engine_kwargs()


def test_only_set_options_are_passed_on() -> None:
    """False and 0 are values that are set."""
    section = SQLAlchemyEngineConfigSection(echo=False, pool_size=0)
    assert section.as_engine_kwargs() == {"echo": False, "pool_size": 0}


def test_all_options() -> None:
    """Each option has the name that create_engine uses."""
    assert SQLAlchemyEngineConfigSection(**ALL_OPTIONS).as_engine_kwargs() == ALL_OPTIONS


def test_create_engine_accepts_all_options(tmp_path: Path) -> None:
    """A SQLite file has a pool that takes all of them, so a misspelled option would fail here."""
    kwargs = SQLAlchemyEngineConfigSection(**ALL_OPTIONS).as_engine_kwargs()
    engine = create_engine(f"sqlite:///{tmp_path / 'test.db'}", **kwargs)
    with engine.connect() as connection:
        assert connection.execute(text("select 1")).scalar() == 1
    engine.dispose()


def test_defaults_work_with_in_memory_sqlite() -> None:
    """The pool of an in-memory SQLite database refuses some pool options, so they must not be passed on by default."""
    engine = create_engine("sqlite://", **SQLAlchemyEngineConfigSection().as_engine_kwargs())
    with engine.connect() as connection:
        assert connection.execute(text("select 1")).scalar() == 1


def test_changing_the_result_does_not_change_the_config() -> None:
    """Such as when code adds an argument that cannot be written in a config file."""
    section = SQLAlchemyEngineConfigSection(connect_args={"timeout": 1})
    section.as_engine_kwargs()["connect_args"]["timeout"] = 2
    assert section.connect_args == {"timeout": 1}


@pytest.mark.parametrize(
    "options",
    [
        {"pool_size": -1},
        {"max_overflow": -2},
        {"pool_timeout": -1},
        {"pool_recycle": -2},
        {"isolation_level": "SERIALISABLE"},
        {"connect_args": "timeout=1"},
    ],
)
def test_invalid_values_are_refused(options: dict[str, Any]) -> None:
    """Fail when loading instead of when connecting."""
    with pytest.raises(ValidationError):
        SQLAlchemyEngineConfigSection(**options)


def test_load_from_file(tmp_path: Path) -> None:
    """connect_args keeps the types of the file."""
    config_file = tmp_path / "config.toml"
    config_file.write_text(
        """
[engine]
pool_size = 10
isolation_level = "READ COMMITTED"

[engine.connect_args]
timeout = 10
application_name = "app"
""",
        encoding="utf-8",
    )

    @dataclass(frozen=True)
    class ExampleConfig(ConfigBase):
        """Config for this test"""

        engine: SQLAlchemyEngineConfigSection = SQLAlchemyEngineConfigSection()

    ExampleConfig.set_filepath(config_file, load=True)
    assert ExampleConfig.get().engine.as_engine_kwargs() == {
        "pool_size": 10,
        "isolation_level": "READ COMMITTED",
        "connect_args": {"timeout": 10, "application_name": "app"},
    }

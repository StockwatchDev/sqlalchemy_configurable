"""Tests for the SQLAlchemyURLConfigSection: how the configured values become a database URL."""

from pathlib import Path

import pytest
from application_settings import ConfigBase, Secret, ValidationError, dataclass
from sqlalchemy import make_url

from sqlalchemy_configurable import SQLAlchemyURLConfigSection

PASSWORD = "p@ss:w/rd?#%"


def test_parts_become_url() -> None:
    """Each part ends up in its own place of the URL."""
    url = SQLAlchemyURLConfigSection(
        drivername="postgresql+psycopg",
        username="app",
        password=Secret("pw"),
        host="db.local",
        port=5433,
        database="appdb",
    ).as_url()
    assert url.render_as_string(hide_password=False) == "postgresql+psycopg://app:pw@db.local:5433/appdb"


def test_parts_that_are_not_set_are_left_out() -> None:
    """No empty strings and no port 0 in the URL."""
    url = SQLAlchemyURLConfigSection(drivername="postgresql", host="db.local").as_url()
    assert (url.username, url.password, url.port, url.database) == (None, None, None, None)


@pytest.mark.parametrize("database", ["", "test.sqlite3"])
def test_sqlite_needs_no_server_parts(database: str) -> None:
    """Without a database, SQLite is in memory."""
    url = SQLAlchemyURLConfigSection(drivername="sqlite", database=database).as_url()
    assert str(url) == (f"sqlite:///{database}" if database else "sqlite://")


def test_special_characters_stay_in_their_part() -> None:
    """A value cannot change another part of the URL."""
    url = SQLAlchemyURLConfigSection(
        drivername="postgresql", username="a@b:c", password=Secret(PASSWORD), host="db.local", database="d?x=1"
    ).as_url()
    assert (url.username, url.password, url.host, url.database) == ("a@b:c", PASSWORD, "db.local", "d?x=1")
    assert not url.query
    # also not after rendering and parsing it again; the database is left out of this, because SQLAlchemy 2.0 does not
    # escape a '?' in it
    parsed = make_url(url.render_as_string(hide_password=False))
    assert (parsed.username, parsed.password, parsed.host) == ("a@b:c", PASSWORD, "db.local")


def test_query() -> None:
    """Query parameters are strings, or lists of strings for repeated ones."""
    url = SQLAlchemyURLConfigSection(
        drivername="mssql+pyodbc", query={"driver": "ODBC Driver 18 for SQL Server", "x": ["1", "2"]}
    ).as_url()
    assert url.query == {"driver": "ODBC Driver 18 for SQL Server", "x": ("1", "2")}


def test_url_string() -> None:
    """The whole URL can be given as one string."""
    text = "postgresql+psycopg://app:pw@db.local:5433/appdb?sslmode=require"
    url = SQLAlchemyURLConfigSection(url=Secret(text)).as_url()
    assert url.render_as_string(hide_password=False) == text


@pytest.mark.parametrize("password", ["abc@XYZ", "abc@XY/ZW", "abc@XY?ZW", "@XYZ"])
def test_url_string_with_unescaped_at_in_password_is_refused(password: str) -> None:
    """SQLAlchemy ends the password at the first '@', so the rest of it would show up as part of the host."""
    with pytest.raises(ValidationError, match="%40") as error_info:
        SQLAlchemyURLConfigSection(url=Secret(f"postgresql://app:{password}@db.local/appdb"))
    assert "XY" not in str(error_info.value)


@pytest.mark.parametrize(
    "text, username, password",
    [
        ("postgresql://app:abc%40XYZ@db.local/appdb", "app", "abc@XYZ"),
        ("postgresql://app@server:pw@db.local/appdb", "app@server", "pw"),
        ("sqlite:///C:/data/me@home.db", None, None),
    ],
)
def test_url_string_with_at_that_is_fine(text: str, username: str | None, password: str | None) -> None:
    """An escaped '@' in the password, one in the username, and one in the path of a file."""
    url = SQLAlchemyURLConfigSection(url=Secret(text)).as_url()
    assert (url.username, url.password) == (username, password)


@pytest.mark.parametrize(
    "parts",
    [
        {"drivername": "sqlite"},
        {"username": "a"},
        {"password": Secret("a")},
        {"host": "a"},
        {"port": 1},
        {"database": "a"},
        {"query": {"a": "b"}},
    ],
)
def test_url_string_and_parts_are_refused(parts: dict[str, object]) -> None:
    """It is unclear which one is meant."""
    with pytest.raises(ValidationError, match="either url or the separate parts"):
        SQLAlchemyURLConfigSection(url=Secret("sqlite://"), **parts)  # type: ignore[arg-type]


def test_parts_without_drivername_are_refused() -> None:
    """There is no default database to fall back on."""
    with pytest.raises(ValidationError, match="drivername"):
        SQLAlchemyURLConfigSection(database="appdb")


def test_nothing_configured() -> None:
    """The default section can be created, so that it can be a default in a config class, but gives no URL: an
    in-memory database when the config is missing would silently lose data."""
    section = SQLAlchemyURLConfigSection()
    with pytest.raises(ValueError, match="no database is configured"):
        section.as_url()


@pytest.mark.parametrize("port", [-1, 65536])
def test_invalid_port_is_refused(port: int) -> None:
    """Fail when loading instead of when connecting."""
    with pytest.raises(ValidationError):
        SQLAlchemyURLConfigSection(drivername="postgresql", port=port)


@pytest.mark.parametrize("drivername", ["post gres", "postgresql://evil", "postgresql+", "+psycopg"])
def test_invalid_drivername_is_refused(drivername: str) -> None:
    """A drivername is '<dialect>' or '<dialect>+<driver>'."""
    with pytest.raises(ValidationError):
        SQLAlchemyURLConfigSection(drivername=drivername)


def test_password_is_not_shown() -> None:
    """Neither the section nor the URL show the password when printed or logged."""
    for section in (
        SQLAlchemyURLConfigSection(drivername="postgresql", username="app", password=Secret("hunter2")),
        SQLAlchemyURLConfigSection(url=Secret("postgresql://app:hunter2@db.local/appdb")),
    ):
        assert "hunter2" not in repr(section)
        assert "hunter2" not in str(section.as_url())
        assert "hunter2" not in repr(section.as_url())


@pytest.mark.parametrize(
    "toml",
    [
        'url = "hunter2"',  # not a URL
        'url = "postgresql://app@db.local:hunter2/appdb"',  # the port is not a number
        'url = "postgresql://app:hunter2@db.local/appdb"\nhost = "other"',
        'drivername = "post gres"\npassword = "hunter2"',
        'password = "hunter2"',
    ],
)
def test_password_is_not_in_errors(toml: str, tmp_path: Path) -> None:
    """A mistake in the file must not put the password in a log."""
    config_file = tmp_path / "config.toml"
    config_file.write_text(f"[database]\n{toml}\n", encoding="utf-8")

    @dataclass(frozen=True)
    class ExampleConfig(ConfigBase):
        """Config for this test"""

        database: SQLAlchemyURLConfigSection = SQLAlchemyURLConfigSection()

    with pytest.raises(ValueError) as error_info:
        ExampleConfig.set_filepath(config_file, load=True)
    # also not in the errors that caused it, which a traceback shows
    error: BaseException | None = error_info.value
    while error is not None:
        assert "hunter2" not in f"{error}{error!r}"
        error = None if error.__suppress_context__ else error.__cause__ or error.__context__


def test_load_from_file(tmp_path: Path) -> None:
    """The way that the config file is meant to be written."""
    config_file = tmp_path / "config.toml"
    config_file.write_text(
        """
[database]
drivername = "mssql+pyodbc"
username = "app"
password = "pw"
host = "db.local"
database = "appdb"

[database.query]
driver = "ODBC Driver 18 for SQL Server"
""",
        encoding="utf-8",
    )

    @dataclass(frozen=True)
    class ExampleConfig(ConfigBase):
        """Config for this test"""

        database: SQLAlchemyURLConfigSection = SQLAlchemyURLConfigSection()

    ExampleConfig.set_filepath(config_file, load=True)
    url = ExampleConfig.get().database.as_url()
    assert url.password == "pw"
    assert url.query["driver"] == "ODBC Driver 18 for SQL Server"

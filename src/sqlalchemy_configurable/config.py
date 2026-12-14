"""ConfigSections for SQLAlchemy"""

from __future__ import annotations

from dataclasses import asdict, field
from typing import TYPE_CHECKING, Annotated, Any, Literal

from application_settings import ConfigSectionBase, Secret, attributes_doc, dataclass
from pydantic import Field
from sqlalchemy import URL, Engine, create_engine, make_url

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncEngine

_IsolationLevel = Literal[
    "SERIALIZABLE", "REPEATABLE READ", "READ COMMITTED", "READ UNCOMMITTED", "AUTOCOMMIT", "SNAPSHOT"
]


@attributes_doc
@dataclass(frozen=True)
class SQLAlchemyEngineConfigSection(ConfigSectionBase):  # pylint: disable=too-many-instance-attributes
    """ConfigSection for the arguments of create_engine. What is not set, gets the default of SQLAlchemy."""

    echo: bool | None = None
    """Whether or not to log the SQL statements. Default: None, i.e. not set."""

    echo_pool: bool | None = None
    """Whether or not to log what the connection pool does. Default: None, i.e. not set."""

    pool_size: Annotated[int, Field(ge=0)] | None = None
    """Number of connections that the pool keeps open; 0 means no limit. Default: None, i.e. not set."""

    max_overflow: Annotated[int, Field(ge=-1)] | None = None
    """Number of connections that may be opened on top of pool_size; -1 means no limit. Not for in-memory SQLite.
    Default: None, i.e. not set."""

    pool_timeout: Annotated[float, Field(ge=0)] | None = None
    """Seconds to wait for a connection from the pool. Not for in-memory SQLite. Default: None, i.e. not set."""

    pool_recycle: Annotated[int, Field(ge=-1)] | None = None
    """Replace connections that are older than this many seconds; -1 means never. Default: None, i.e. not set."""

    pool_pre_ping: bool | None = None
    """Whether or not to test a connection before it is used. Default: None, i.e. not set."""

    pool_use_lifo: bool | None = None
    """Whether or not to hand out the most recently used connection first. Not for in-memory SQLite. Default: None,
    i.e. not set."""

    isolation_level: _IsolationLevel | None = None
    """Transaction isolation level of all connections; which ones work depends on the database. Default: None, i.e.
    not set."""

    connect_args: dict[str, Any] = field(default_factory=dict)
    """Arguments for the connect() function of the driver. Their values are shown when the config is printed, so put
    the password in the URL section. Only use values that a config file can hold; pass an object, such as an
    SSLContext, to create_engine in your code. A reference such as '${env:DB_TIMEOUT}' always gives text, so write
    a number that the driver needs in the file itself. Default: {}."""

    def as_engine_kwargs(self) -> dict[str, Any]:
        """Create the keyword arguments for create_engine, without those that are not set."""
        # asdict copies, so that changing the result does not change the config
        return {name: value for name, value in asdict(self).items() if value not in (None, {})}


@attributes_doc
@dataclass(frozen=True)
class SQLAlchemyURLConfigSection(ConfigSectionBase):  # pylint: disable=too-many-instance-attributes
    """ConfigSection for the URL of a database: either one string or its separate parts."""

    url: Secret[str] | None = None
    """The whole URL, such as 'sqlite:///app.db'; it cannot be combined with any of the parts below. In the password,
    write '@' as %40 and '%' as %25. A reference such as '${env:DATABASE_URL}' must be the whole value; for only the
    password, use the parts below. In strict mode the URL must be a reference, also without a password, whereas parts
    other than the password can be written in the file. Default: None."""

    drivername: Annotated[str, Field(pattern=r"^(\w+(\+\w+)?)?$")] = ""
    """The dialect and optionally the driver, such as 'sqlite' or 'postgresql+psycopg'. There is no default database.
    Default: ''."""

    username: str = ""
    """User to connect as; '' means not set. Default: ''."""

    password: Secret[str] | None = None
    """Password of the user. Default: None."""

    host: str = ""
    """Name or address of the database server; '' means not set. Default: ''."""

    port: Annotated[int, Field(ge=0, le=65535)] = 0
    """Port of the database server; 0 means not set. Default: 0."""

    database: str = ""
    """Name of the database, or for SQLite the path of the file. A relative path starts at the folder that the program
    is started from, not that of the config file, and SQLite creates a file that is not there. SQLite without it is in
    memory. Default: ''."""

    query: dict[str, str | list[str]] = field(default_factory=dict)
    """Query parameters of the URL, which are options for the dialect or the driver. Unlike the password, their values
    are shown when the URL is printed or logged. Default: {}."""

    def __post_init__(self) -> None:
        has_parts = any(
            (self.drivername, self.username, self.password, self.host, self.port, self.database, self.query)
        )
        if self.url is not None and has_parts:
            raise ValueError("set either url or the separate parts of the URL, not both")
        if self.url is None and has_parts and not self.drivername:
            raise ValueError("drivername is required when url is not set")
        if self.url is not None:
            self.as_url()  # fail when loading the config instead of when connecting

    def as_url(self) -> URL:
        """Create the SQLAlchemy URL of the database."""
        if self.url is not None:
            text = self.url.get_secret_value()
            try:
                url = make_url(text)
            except Exception:
                # from None: the message of SQLAlchemy or int() can contain (a part of) the password
                raise ValueError("url is not a valid database URL") from None
            # SQLAlchemy ends the password at the first '@'; after the ':' that starts it, there may only be that one
            if url.password is not None and text.partition("://")[2].partition(":")[2].count("@") > 1:
                raise ValueError("url has more than one '@' after the username; write an '@' in a value as %40")
            return url
        if not self.drivername:
            raise ValueError("no database is configured: set url or drivername")
        return URL.create(
            drivername=self.drivername,
            username=self.username or None,
            password=None if self.password is None else self.password.get_secret_value(),
            host=self.host or None,
            port=self.port or None,
            database=self.database or None,
            query=self.query,
        )


@attributes_doc
@dataclass(frozen=True)
class SQLAlchemyConfigSection(ConfigSectionBase):
    """ConfigSection for SQLAlchemy: the URL of a database and the arguments of create_engine."""

    url: SQLAlchemyURLConfigSection = SQLAlchemyURLConfigSection()
    """The URL of the database."""

    engine: SQLAlchemyEngineConfigSection = SQLAlchemyEngineConfigSection()
    """The arguments of create_engine."""

    def as_url(self) -> URL:
        """Create the SQLAlchemy URL of the database."""
        return self.url.as_url()

    def as_engine_kwargs(self) -> dict[str, Any]:
        """Create the keyword arguments for create_engine, without those that are not set."""
        return self.engine.as_engine_kwargs()

    def _merged_kwargs(self, kwargs: dict[str, Any]) -> dict[str, Any]:
        """The configured arguments, with those that are given in code added to them or replacing them."""
        configured = self.as_engine_kwargs()
        merged = configured | kwargs
        if "connect_args" in configured and "connect_args" in kwargs:
            merged["connect_args"] = configured["connect_args"] | kwargs["connect_args"]
        return merged

    def create_engine(self, **kwargs: Any) -> Engine:
        """Create the engine. Keyword arguments are passed on to create_engine of SQLAlchemy and win over the config;
        connect_args are merged with those of the config. A configured option cannot be removed here, so if it does not
        fit an argument, such as pool_size with poolclass=NullPool, call create_engine of SQLAlchemy with as_url()."""
        return create_engine(self.as_url(), **self._merged_kwargs(kwargs))

    def create_async_engine(self, **kwargs: Any) -> AsyncEngine:
        """Create the asyncio engine, which needs a driver for asyncio and 'sqlalchemy_configurable[asyncio]'.
        Keyword arguments are handled as by create_engine."""
        # imported here, because it needs the greenlet package of the asyncio extra
        from sqlalchemy.ext.asyncio import create_async_engine  # pylint: disable=import-outside-toplevel

        return create_async_engine(self.as_url(), **self._merged_kwargs(kwargs))

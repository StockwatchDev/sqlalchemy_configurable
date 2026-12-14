"""ConfigSections for SQLAlchemy"""

from dataclasses import field
from typing import Annotated

from application_settings import ConfigSectionBase, Secret, attributes_doc, dataclass
from pydantic import Field
from sqlalchemy import URL, make_url


@attributes_doc
@dataclass(frozen=True)
class SQLAlchemyURLConfigSection(ConfigSectionBase):  # pylint: disable=too-many-instance-attributes
    """ConfigSection for the URL of a database: either one string or its separate parts."""

    url: Secret[str] | None = None
    """The whole URL, such as 'sqlite:///app.db'; it cannot be combined with any of the parts below. In the password,
    write '@' as %40 and '%' as %25. Default: None."""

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

"""Entry point of the sqlalchemy_configurable library, collects all exportable items."""

from sqlalchemy_configurable._version import __version__
from sqlalchemy_configurable.config import SQLAlchemyURLConfigSection

__all__ = [
    "__version__",
    "SQLAlchemyURLConfigSection",
]

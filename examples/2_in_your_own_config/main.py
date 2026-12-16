"""Main function"""

import sqlite3

from config import ExampleConfig
from sqlalchemy import text


class ExampleConnection(sqlite3.Connection):
    """A Python object, which cannot be written in a config file."""


def main() -> int:
    """Create the engine with an argument from code, next to those of the config file."""
    # connect_args given here are merged with those of the config file
    engine = ExampleConfig.get().sqlalchemy_config.create_engine(connect_args={"factory": ExampleConnection})
    print(f"url = {engine.url}")
    with engine.connect() as connection:
        print(f"busy_timeout = {connection.execute(text('PRAGMA busy_timeout')).scalar()}")
        print(f"connection = {type(connection.connection.dbapi_connection).__name__}")
    engine.dispose()
    return 0

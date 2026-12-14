"""Main function"""

from sqlalchemy import text

from sqlalchemy_configurable import engine_from_cli


def main() -> int:
    """Create the engine that the config file describes and query the database with it."""
    engine = engine_from_cli()
    print(f"url = {engine.url}")
    with engine.connect() as connection:
        # SQLite's busy_timeout, in milliseconds, is the 'timeout' of connect_args
        print(f"busy_timeout = {connection.execute(text('PRAGMA busy_timeout')).scalar()}")
    engine.dispose()
    return 0

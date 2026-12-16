# Install the package #

`sqlalchemy_configurable` is available for [pypi](https://pypi.org/project/sqlalchemy_configurable/)
and can hence be installed with [pip](https://pypi.org/project/pip) or
[poetry](https://python-poetry.org). The package is not available on
[conda](https://docs.conda.io/en/latest/).

If you don't want to wait for a release and prefer to try the develop version, then you
can install from our repo.

=== "Windows"
    ```python
    # From pypi with pip:
    py -m pip install -U sqlalchemy_configurable

    # From pypi with poetry:
    poetry add sqlalchemy_configurable

    # From the repo with pip:
    py -m pip install "sqlalchemy_configurable @ git+https://github.com/StockwatchDev/sqlalchemy_configurable@develop"

    # From the repo with poetry:
    poetry add git+https://github.com/StockwatchDev/sqlalchemy_configurable#develop
    ```

=== "Linux"
    ```python
    # From pypi with pip:
    python -m pip install -U sqlalchemy_configurable

    # From pypi with poetry:
    poetry add sqlalchemy_configurable

    # From the repo with pip:
    python -m pip install "sqlalchemy_configurable @ git+https://github.com/StockwatchDev/sqlalchemy_configurable@develop"

    # From the repo with poetry:
    poetry add git+https://github.com/StockwatchDev/sqlalchemy_configurable#develop
    ```

We have direct dependencies on the following package(s):

- [SQLAlchemy](https://pypi.org/project/SQLAlchemy/), version 2.0.41 or newer, below 3.
- [application_settings](https://pypi.org/project/application_settings/)
- [pydantic](https://pypi.org/project/pydantic/)

For `create_async_engine()`, install the extra `asyncio`: `"sqlalchemy_configurable[asyncio]"`.

Database drivers, such as `psycopg`, `pyodbc` or `aiosqlite`, are not dependencies; install the one for your database
yourself. SQLite's synchronous driver is part of Python.

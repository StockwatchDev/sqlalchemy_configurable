# sqlalchemy_configurable - version develop (to become 0.1.0) #

[![pypi](https://img.shields.io/pypi/v/sqlalchemy_configurable.svg)](https://pypi.python.org/pypi/sqlalchemy_configurable)
[![versions](https://img.shields.io/pypi/pyversions/sqlalchemy_configurable.svg)](https://github.com/StockwatchDev/sqlalchemy_configurable)
[![Checked with mypy](http://www.mypy-lang.org/static/mypy_badge.svg)](http://mypy-lang.org/)
[![linting: pylint](https://img.shields.io/badge/linting-pylint-yellowgreen)](https://github.com/PyCQA/pylint)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)
[![Imports: isort](https://img.shields.io/badge/%20imports-isort-%231674b1?style=flat&labelColor=ef8336)](https://pycqa.github.io/isort/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

Facilitates file-based configuration of [`SQLAlchemy`](https://pypi.org/project/SQLAlchemy/) database engines,
through the use of an [`application_settings`](https://github.com/StockwatchDev/application_settings) ConfigSection.

## Installation ##

```console
python -m pip install sqlalchemy_configurable
```

This installs `SQLAlchemy` 2.0.41 or newer along with it, but no database driver: install the one for your database.
For `asyncio`, install `"sqlalchemy_configurable[asyncio]"`.

## Usage ##

The `url` section says which database to use, the `engine` section holds the arguments of SQLAlchemy's
`create_engine`. What you do not set, gets the default of SQLAlchemy.

```toml
[sqlalchemy_config.url]
drivername = "sqlite"
database = "app.db"

# query parameters of the URL, for the dialect or the driver; their values are strings
[sqlalchemy_config.url.query]
timeout = "10"

[sqlalchemy_config.engine]
pool_pre_ping = true

# arguments for the connect() function of the driver; their values keep their type
[sqlalchemy_config.engine.connect_args]
check_same_thread = false
```

A relative path of an SQLite database starts at the folder that the program is started from.

Instead of the separate parts, you can give the whole URL as one string. A reference to an environment variable or a
secret file must be the whole value:

```toml
[sqlalchemy_config.url]
url = "${env:DATABASE_URL,sqlite:///app.db}"
```

In a URL string, write `@` in the password as `%40` and `%` as `%25`. The separate parts need no escaping.

### Passwords ###

Do not write a password in the config file. Refer to an environment variable with `${env:DB_PASSWORD}`, or to a file
in a folder with secrets with `${secret:db_password}`:

```toml
[application_config]
secrets_dir = "secrets"
strict_mode = true  # refuses a password or URL string that is written in this file

[sqlalchemy_config.url]
drivername = "postgresql+psycopg"
username = "app"
password = "${secret:db_password}"
host = "db.local"
database = "appdb"
```

The password is not shown when the config or the URL is printed. The values in `query` and `connect_args` are shown, so
keep secrets out of them.

### Without writing code ###

To check what a config file gives, run:

```console
python -m sqlalchemy_configurable -c config.toml
```

This prints the URL and the engine arguments, with secrets masked. It does not connect to the database.

The same config file can be used from your code with `engine_from_cli()`, which reads the `-c` option and returns an
`Engine`:

```python
from sqlalchemy import text

from sqlalchemy_configurable import engine_from_cli

engine = engine_from_cli()
with engine.connect() as connection:
    print(connection.execute(text("select 1")).scalar())
```

Run your application with `-c config.toml`.

### With your own config class ###

If your application has more settings, add a `SQLAlchemyConfigSection` to your config:

```python
from application_settings import ConfigBase, config_filepath_from_cli, dataclass
from sqlalchemy import text

from sqlalchemy_configurable import SQLAlchemyConfigSection


@dataclass(frozen=True)
class ExampleConfig(ConfigBase):
    """Config for the application."""

    sqlalchemy_config: SQLAlchemyConfigSection = SQLAlchemyConfigSection()


config_filepath_from_cli(ExampleConfig, load=True)

engine = ExampleConfig.get().sqlalchemy_config.create_engine()
with engine.connect() as connection:
    print(connection.execute(text("select 1")).scalar())
```

Keyword arguments of `create_engine()` are passed on to SQLAlchemy and win over the config file; `connect_args` are
merged with those of the file, so that you can add objects such as an `SSLContext`. With an `asyncio` driver, use
`create_async_engine()`. Create an engine once and keep it, because it holds the connection pool.

The `-c` option is read from the command line of your own program, so start your application with it, such as
`python main.py -c config.toml`; a web application can call `uvicorn.run(app)` from there. The command
`uvicorn main:app` does not accept `-c`: the file is then looked for in the default location in your home folder, and
without a file no database is configured. To use a file with that command, give the path in your code: replace
`config_filepath_from_cli(ExampleConfig, load=True)` by `ExampleConfig.set_filepath("config.toml", load=True)`, or,
without a config class of your own, call `SQLAlchemyStandaloneConfig.set_filepath("config.toml", load=True)` and use
`SQLAlchemyStandaloneConfig.get().sqlalchemy_config.create_engine()` instead of `engine_from_cli()`.

The [examples](https://github.com/StockwatchDev/sqlalchemy_configurable/tree/develop/examples) show this, also with
FastAPI. See the [documentation](https://stockwatchdev.github.io/sqlalchemy_configurable/develop/) for all options.

## Security ##

To report a vulnerability, please read the
[security policy](https://github.com/StockwatchDev/sqlalchemy_configurable/blob/develop/SECURITY.md).

## License ##

This project is licensed under the terms of the MIT license.

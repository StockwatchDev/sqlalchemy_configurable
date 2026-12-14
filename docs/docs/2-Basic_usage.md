# Basic usage #

The `sqlalchemy_configurable` package makes the database engine of [`SQLAlchemy`](https://pypi.org/project/SQLAlchemy/)
configurable in a file. This guide explains how to use it in your Python application. The examples in the
[repo](https://github.com/StockwatchDev/sqlalchemy_configurable/tree/develop/examples) are complete and are run by its
tests.

## Configuration file ##

A config file has a section for the URL of the database and one for the arguments of `create_engine`:

```toml
[sqlalchemy_config.url]
drivername = "mssql+pyodbc"
username = "app"
password = "${env:DB_PASSWORD}"
host = "db.local"
database = "appdb"

# query parameters of the URL, for the dialect or the driver; their values are strings
[sqlalchemy_config.url.query]
driver = "ODBC Driver 18 for SQL Server"

[sqlalchemy_config.engine]
pool_size = 10
pool_pre_ping = true

# arguments for the connect() function of the driver; their values keep their type
[sqlalchemy_config.engine.connect_args]
timeout = 10
```

All options are listed in [Configuration options](3-Configuration.md).

### The URL as one string ###

Instead of the parts, the URL can be given as one string, for instance from the environment:

```toml
[sqlalchemy_config.url]
url = "${env:DATABASE_URL}"
```

A config file with both `url` and one of the parts is refused. In a URL string, write `@` in the password as `%40` and
`%` as `%25`; the separate parts need no escaping. A reference must be the whole value: a reference to only the password
inside the string is not filled in, so use the parts for that.

### Passwords and other secrets ###

Values can refer to an environment variable with `${env:VAR_NAME}`, or to a file with `${secret:file_name}` in the
folder that `secrets_dir` in the table `[application_config]` names. See
[application_settings](https://github.com/StockwatchDev/application_settings) for the details.

With `strict_mode = true` in `[application_config]`, a `password` or `url` that is written in the file itself is
refused; we recommend that. In strict mode the URL string must be a reference, also if it has no password.

The password is not shown when the config or the URL is printed. The values of `query` and `connect_args` are, so keep
secrets out of them.

## Using the configuration ##

### Without writing code ###

To check what a config file gives, run:

```console
python -m sqlalchemy_configurable -c config.toml
```

This prints the URL and the engine arguments, with secrets masked, and the warnings and errors about the file. It does
not connect to the database, so it does not notice a problem that only SQLAlchemy reports, such as an unknown database.

From your own code, `engine_from_cli()` reads the file given with `-c` and returns the `Engine`. Both use the config
class `SQLAlchemyStandaloneConfig`, in which the options are in the table `[sqlalchemy_config]`.

### With your own config class ###

If your application has more settings, define a module to load and manage its configuration, for example `config.py`:

```python
from application_settings import ConfigBase, config_filepath_from_cli, dataclass

from sqlalchemy_configurable import SQLAlchemyConfigSection


@dataclass(frozen=True)
class ExampleConfig(ConfigBase):
    """Config for the application."""

    sqlalchemy_config: SQLAlchemyConfigSection = SQLAlchemyConfigSection()


# Load config.
config_filepath_from_cli(ExampleConfig, load=True)
```

and create the engine where you need it:

```python
from config import ExampleConfig

engine = ExampleConfig.get().sqlalchemy_config.create_engine()
```

Create an engine once and keep it, because it holds the connection pool.

The `-c` option is read from the command line of your own program, so start your application with it, such as
`python main.py -c config.toml`. The command `uvicorn main:app` does not accept `-c`: the file is then looked for in the
default location in your home folder, and without a file no database is configured. To use a file with that command,
give the path in your code: `ExampleConfig.set_filepath("config.toml", load=True)`.

### Arguments from code ###

Keyword arguments of `create_engine()` are passed on to SQLAlchemy and win over the config file. `connect_args` are
merged with those of the file, so that you can add an object that a file cannot hold:

```python
engine = ExampleConfig.get().sqlalchemy_config.create_engine(connect_args={"factory": MyConnection})
```

A configured option cannot be removed this way. If one does not fit an argument, such as `pool_size` with
`poolclass=NullPool`, which Alembic uses, then call `create_engine` of SQLAlchemy with `as_url()`.

### asyncio ###

With a driver for `asyncio`, such as `postgresql+asyncpg` or `sqlite+aiosqlite`, use `create_async_engine()`, which
takes the same arguments and returns an `AsyncEngine`. It needs the extra `asyncio`.

## Good to know ##

### What is checked when loading ###

The following is refused when the config is loaded, with a message that names the parameter and not the password:

- A `url` together with one of the parts, or parts without `drivername`.
- A `url` that is not a database URL, or one with a password and an unescaped `@`.
- A `drivername` that is not of the form `dialect` or `dialect+driver`, and a port outside 0 to 65535.
- Pool values that have no meaning, and an isolation level that is not one of the possibilities.

Whether the database exists and the options fit it is only known when the engine is created or connects.

### Misspelled parameters ###

If you misspell a parameter in the config file, for instance `pool_sise` instead of `pool_size`, then you get the
default. With `application_settings` 0.7 or newer, such a parameter is logged as a warning, and refused in strict mode.
Versions before 0.7 ignore it without a message; check the output of `python -m sqlalchemy_configurable` then.

### SQLite ###

A relative path in `database` starts at the folder that the program is started from, not that of the config file, and
SQLite creates a file that is not there. Without `database`, the database is in memory, whose pool does not accept
`max_overflow`, `pool_timeout` and `pool_use_lifo`.

### The URL as a string ###

To pass the URL to something that wants a string, use `render_as_string(hide_password=False)`; `str()` masks the
password. SQLAlchemy 2.0 does not escape a `?` in the name of the database then.

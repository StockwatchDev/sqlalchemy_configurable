# Configuration Options #

This document provides a tabular overview of the configuration options available in the `sqlalchemy_configurable`
module. The tables are generated from the code. For what the options of SQLAlchemy mean, see the
[documentation of SQLAlchemy](https://docs.sqlalchemy.org/en/20/core/engines.html).

The examples assume that your config class has a field `sqlalchemy_config: SQLAlchemyConfigSection`. It has two
sections, `url` and `engine`, which are the TOML tables within `sqlalchemy_config`; if you name the field differently,
the table names change accordingly.

TOML has no value for "nothing": an option that is shown as "not set" is left out of the file, and then SQLAlchemy uses
its own default. Values outside the listed options, and combinations that do not work, such as `url` together with
`host`, are rejected when the configuration is loaded, see [Basic usage](2-Basic_usage.md#what-is-checked-when-loading).

<!-- BEGIN GENERATED OPTIONS (helperscripts/generate_configuration_page.py) -->

## The url section ##

TOML table: `[sqlalchemy_config.url]`

ConfigSection for the URL of a database: either one string or its separate parts.

| **Option** | **Type** | **Default** | **Description** |
| --- | --- | --- | --- |
| url | str (secret) | not set | The whole URL, such as 'sqlite:///app.db'; it cannot be combined with any of the parts below. In the password, write '@' as %40 and '%' as %25. A reference such as '${env:DATABASE_URL}' must be the whole value; for only the password, use the parts below. In strict mode the URL must be a reference, also without a password, whereas parts other than the password can be written in the file. |
| drivername | str | `""` | The dialect and optionally the driver, such as 'sqlite' or 'postgresql+psycopg'. There is no default database. |
| username | str | `""` | User to connect as; '' means not set. |
| password | str (secret) | not set | Password of the user. |
| host | str | `""` | Name or address of the database server; '' means not set. |
| port | int | `0` | Port of the database server; 0 means not set. |
| database | str | `""` | Name of the database, or for SQLite the path of the file. A relative path starts at the folder that the program is started from, not that of the config file, and SQLite creates a file that is not there. SQLite without it is in memory. |
| query | table of str = str \| list[str] | `{}` | Query parameters of the URL, which are options for the dialect or the driver. Unlike the password, their values are shown when the URL is printed or logged. |

## The engine section ##

TOML table: `[sqlalchemy_config.engine]`

ConfigSection for the arguments of create_engine. What is not set, gets the default of SQLAlchemy.

| **Option** | **Type** | **Default** | **Description** |
| --- | --- | --- | --- |
| echo | bool | not set | Whether or not to log the SQL statements. |
| echo_pool | bool | not set | Whether or not to log what the connection pool does. |
| pool_size | int | not set | Number of connections that the pool keeps open; 0 means no limit. |
| max_overflow | int | not set | Number of connections that may be opened on top of pool_size; -1 means no limit. Not for in-memory SQLite. |
| pool_timeout | float | not set | Seconds to wait for a connection from the pool. Not for in-memory SQLite. |
| pool_recycle | int | not set | Replace connections that are older than this many seconds; -1 means never. |
| pool_pre_ping | bool | not set | Whether or not to test a connection before it is used. |
| pool_use_lifo | bool | not set | Whether or not to hand out the most recently used connection first. Not for in-memory SQLite. |
| isolation_level | "SERIALIZABLE" \| "REPEATABLE READ" \| "READ COMMITTED" \| "READ UNCOMMITTED" \| "AUTOCOMMIT" \| "SNAPSHOT" | not set | Transaction isolation level of all connections; which ones work depends on the database. |
| connect_args | table of str = any | `{}` | Arguments for the connect() function of the driver. Their values are shown when the config is printed, so put the password in the URL section. Only use values that a config file can hold; pass an object, such as an SSLContext, to create_engine in your code. A reference such as '${env:DB_TIMEOUT}' always gives text, so write a number that the driver needs in the file itself. |

<!-- END GENERATED OPTIONS -->

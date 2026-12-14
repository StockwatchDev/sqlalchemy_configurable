# Changelog #

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0.dev0] - Unreleased ##

### Added 0.1.0 ###

- Project scaffolding: packaging with Poetry, tox environments and GitHub workflows.
- A `SQLAlchemyURLConfigSection` for the database URL, given as one string or as separate parts with query
  parameters. The password is a `Secret`, so it is not shown when the config or the URL is printed.
- A `SQLAlchemyEngineConfigSection` for the arguments of `create_engine`: logging, the connection pool,
  isolation level and `connect_args`. Only what is set is passed on.
- A `SQLAlchemyConfigSection` that combines the two, with `create_engine()` and `create_async_engine()`; for
  the latter there is an extra `asyncio`. Passwords can be references to environment variables or secret files.
- Show what a config file gives, with secrets masked, with `python -m sqlalchemy_configurable -c config.toml`, or
  create the engine with `engine_from_cli()`. Both use the new `SQLAlchemyStandaloneConfig`.
- Examples, also with FastAPI and an `asyncio` engine, and a README with usage.
- Documentation with a generated overview of all options, and workflows that publish it and the releases to PyPI.

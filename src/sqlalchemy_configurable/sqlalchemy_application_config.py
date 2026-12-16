"""Module that defines a Config for an application that uses sqlalchemy-configurable and no other application settings"""

import logging
from argparse import ArgumentParser
from typing import Any

from application_settings import ConfigBase, attributes_doc, config_filepath_from_cli, dataclass
from sqlalchemy import URL, Engine

from sqlalchemy_configurable.config import SQLAlchemyConfigSection

_MASK = "***"


@attributes_doc
@dataclass(frozen=True)
class SQLAlchemyStandaloneConfig(ConfigBase):
    """Utility config class for applications that only use sqlalchemy-configurable and no other application-settings"""

    sqlalchemy_config: SQLAlchemyConfigSection = SQLAlchemyConfigSection()
    """The SQLAlchemy configuration section."""


def _section_from_cli(add_help: bool) -> SQLAlchemyConfigSection:
    """Load the config file that is passed on the command line with '-c' and return its section. add_help says whether
    '--help' shows the help of this package and exits, which is only right for its own command."""
    # a parser of our own: the default one of application_settings is shared, so '-c' can be added to it only once
    config_filepath_from_cli(
        SQLAlchemyStandaloneConfig,
        parser=ArgumentParser(description="Show the database config of a config file", add_help=add_help),
        load=True,
    )
    filepath = SQLAlchemyStandaloneConfig.filepath()
    # a file that is not found is fine if it is the default location, but not if it was asked for
    if filepath is not None and filepath != SQLAlchemyStandaloneConfig.default_filepath() and not filepath.is_file():
        raise FileNotFoundError(f"config file not found: {filepath}")
    return SQLAlchemyStandaloneConfig.get().sqlalchemy_config


def engine_from_cli(**kwargs: Any) -> Engine:
    """Create the engine for the config file that is passed on the command line with '-c'. Keyword arguments are passed
    on to create_engine, as by SQLAlchemyConfigSection.create_engine."""
    return _section_from_cli(add_help=False).create_engine(**kwargs)


def _masked(url: URL) -> str:
    """The URL with its password and the values of its query hidden, because those may be secrets too."""
    text = url.set(query={}).render_as_string()
    # not set in the URL, which would encode the mask
    return text + ("?" + "&".join(f"{key}={_MASK}" for key in url.query) if url.query else "")


def print_config_from_cli() -> None:
    """Print the URL and the engine arguments of the config file that is passed on the command line with '-c'."""
    # show what application_settings warns about, such as a file format or a reference that it cannot use
    logging.basicConfig(format="%(levelname)s: %(message)s")
    try:
        section = _section_from_cli(add_help=True)
        url = section.as_url()
    # a message is more useful here than a traceback; ValueError includes pydantic's ValidationError
    except (ValueError, OSError) as error:
        raise SystemExit(f"invalid configuration: {error}") from error
    print(f"url = {_masked(url)}")
    for name, value in section.as_engine_kwargs().items():
        if name == "connect_args":
            value = dict.fromkeys(value, _MASK)
        print(f"{name} = {value!r}")

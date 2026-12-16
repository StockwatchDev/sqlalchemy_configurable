"""File containing the config of the example."""

from application_settings import ConfigBase, config_filepath_from_cli, dataclass

from sqlalchemy_configurable import SQLAlchemyConfigSection


@dataclass(frozen=True)
class ExampleConfig(ConfigBase):
    """Config for third example."""

    sqlalchemy_config: SQLAlchemyConfigSection = SQLAlchemyConfigSection()


# Load config.
config_filepath_from_cli(ExampleConfig, load=True)

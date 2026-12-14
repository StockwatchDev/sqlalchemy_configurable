"""File containing the config of the example."""

from application_settings import ConfigBase, config_filepath_from_cli, dataclass

from sqlalchemy_configurable import SQLAlchemyConfigSection


@dataclass(frozen=True)
class ExampleConfig(ConfigBase):
    """Config for second example."""

    sqlalchemy_config: SQLAlchemyConfigSection = SQLAlchemyConfigSection()
    # other sections and parameters of your application go here


# Load config.
config_filepath_from_cli(ExampleConfig, load=True)

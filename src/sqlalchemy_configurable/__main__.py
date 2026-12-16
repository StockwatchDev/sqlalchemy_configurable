"""Show what a config file gives: 'python -m sqlalchemy_configurable -c config.toml'."""

from sqlalchemy_configurable.sqlalchemy_application_config import print_config_from_cli

if __name__ == "__main__":
    print_config_from_cli()

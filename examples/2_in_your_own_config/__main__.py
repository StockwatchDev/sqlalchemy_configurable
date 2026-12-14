"""Query a database with an engine that is configured in the config class of your application.
To run this example: from the project root, call:
'poetry run python ./examples/2_in_your_own_config -c ./examples/2_in_your_own_config/config.toml'
"""

import config  # pylint: disable=unused-import  # isort: skip

import sys

from main import main

sys.exit(main())

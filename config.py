"""
Loads the pokedexCards configuration from config.toml, so appearance and
behavior parameters are editable without touching the code.
"""

import os
import sys

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib

CONFIG_PATH = "config.toml"


def load_config(path=CONFIG_PATH):
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"Can't find '{path}'. This file holds the program's "
            "configurable parameters (paths, sizes, colors...); restore "
            "the copy from the repository or create one from it."
        )
    with open(path, "rb") as f:
        return tomllib.load(f)

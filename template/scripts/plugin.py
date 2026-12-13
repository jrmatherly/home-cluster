import os
from typing import Any

import makejinja
import validate

# `just template render-fixture` points this at a test fixture.
CONFIG_FILE = os.environ.get('HOME_CLUSTER_CONFIG', 'cluster.toml')


# makejinja adds import_paths (this directory) to sys.path, and both
# makejinja and pydantic come from the uv project environment, so the
# validator runs in-process.
def validate_config() -> dict[str, Any]:
    try:
        return validate.load(CONFIG_FILE)
    except validate.ConfigError as e:
        raise RuntimeError(f"config validation failed:\n{e}") from None


class Plugin(makejinja.plugin.Plugin):
    def data(self) -> makejinja.plugin.Data:
        return validate_config()

import json
import os
import sys

from .config import Config, ConfigError
from .logs import configure_logging
from .server import Service, install_signal_handlers


def main() -> int:
    try:
        config = Config.from_env(os.environ)
    except ConfigError as error:
        print(json.dumps({"level": "ERROR", "message": "invalid configuration", "errors": error.errors}), file=sys.stderr)
        return 2
    logger = configure_logging(config.log_level)
    service = Service(config, logger)
    install_signal_handlers(service)
    drained = service.run()
    return 0 if drained else 1


if __name__ == "__main__":
    sys.exit(main())

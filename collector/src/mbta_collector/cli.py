import os
import sys
from collections.abc import Mapping

from mbta_collector.errors import CollectorException
from mbta_collector.settings import load_settings


def run(env: Mapping[str, str]) -> int:
    try:
        settings = load_settings(env)
    except CollectorException as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(f"Loaded {settings}")

    return 0


def main() -> None:
    sys.exit(run(os.environ))

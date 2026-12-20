from collections.abc import Mapping
from dataclasses import dataclass, field

from mbta_collector.errors import CollectorException


@dataclass(frozen=True)
class Settings:
    """
    Everything the collector reads from the environment.
    """

    mbta_api_key: str = field(repr=False)
    database_url: str = field(repr=False)
    poll_interval_seconds: int


class ConfigError(CollectorException):
    """
    An exception raised if the environment variables are not valid.
    """


def _get_env(env: Mapping[str, str], name: str) -> str | None:
    return env.get(name, "").strip() or None


def _required(env: Mapping[str, str], name: str) -> str | ConfigError:
    value = _get_env(env, name)

    if not value:
        return ConfigError(f"{name} is missing from the environment.")

    return value


def _positive_int(env: Mapping[str, str], name: str, default: int) -> int | ConfigError:
    var = _get_env(env, name) or default
    try:
        value = int(var)

        if value < 1:
            return ConfigError(f"{name} must be at least 1.")

        return value
    except ValueError:
        return ConfigError(f"{name} must be a whole number, not {var!r}.")


def load_settings(env: Mapping[str, str]) -> Settings:
    mbta_api_key = _required(env, "MBTA_API_KEY")
    database_url = _required(env, "DATABASE_URL")
    poll_interval_seconds = _positive_int(env, "POLL_INTERVAL_SECONDS", 60)

    if (
        isinstance(mbta_api_key, ConfigError)
        or isinstance(database_url, ConfigError)
        or isinstance(poll_interval_seconds, ConfigError)
    ):
        raise ConfigError(
            "\n".join(
                [
                    str(val)
                    for val in [mbta_api_key, database_url, poll_interval_seconds]
                    if isinstance(val, ConfigError)
                ]
            )
        )

    return Settings(
        mbta_api_key=mbta_api_key,
        database_url=database_url,
        poll_interval_seconds=poll_interval_seconds,
    )

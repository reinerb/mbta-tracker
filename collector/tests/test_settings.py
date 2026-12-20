import pytest

from mbta_collector.settings import ConfigError, Settings, load_settings

VALID_ENV = {
    "MBTA_API_KEY": "asdfasdfasdf",
    "DATABASE_URL": "postgresql://user:pass@localhost:5432/mbta",
}


def test_valid_env_produces_settings_object():
    settings = load_settings(
        {
            **VALID_ENV,
            "POLL_INTERVAL_SECONDS": "90",
        }
    )
    assert isinstance(settings, Settings)
    assert settings.mbta_api_key == "asdfasdfasdf"
    assert settings.database_url == "postgresql://user:pass@localhost:5432/mbta"
    assert settings.poll_interval_seconds == 90


def test_poll_interval_falls_back_to_default():
    settings = load_settings(VALID_ENV)
    assert settings.poll_interval_seconds == 60


def test_empty_poll_interval_falls_back_to_default():
    settings = load_settings(
        {
            **VALID_ENV,
            "POLL_INTERVAL_SECONDS": "     ",
        }
    )
    assert settings.poll_interval_seconds == 60


def test_secrets_never_appear_in_repr():
    settings = load_settings(VALID_ENV)
    assert "asdfasdfasdf" not in repr(settings)
    assert "postgresql://user:pass@localhost:5432/mbta" not in repr(settings)


def test_string_keys_are_trimmed():
    settings = load_settings(
        {
            "MBTA_API_KEY": "  asdfasdfasdf  ",
            "DATABASE_URL": "postgresql://user:pass@localhost:5432/mbta  ",
        }
    )
    assert settings.mbta_api_key == "asdfasdfasdf"
    assert settings.database_url == "postgresql://user:pass@localhost:5432/mbta"


def test_missing_required_keys_raise():
    with pytest.raises(
        ConfigError, match="MBTA_API_KEY is missing from the environment"
    ):
        load_settings(
            {
                "DATABASE_URL": "postgresql://user:pass@localhost:5432/mbta",
            }
        )


def test_both_required_keys_missing_names_both_in_error():
    with pytest.raises(
        ConfigError,
        match=r"MBTA_API_KEY is missing from the environment\.\nDATABASE_URL is missing from the environment\.",
    ):
        load_settings({})


def test_empty_required_keys_are_rejected():
    with pytest.raises(ConfigError, match="is missing from the environment"):
        load_settings(
            {
                "MBTA_API_KEY": "",
                "DATABASE_URL": "postgresql://user:pass@localhost:5432/mbta",
            }
        )


def test_whitespace_only_required_keys_are_rejected():
    with pytest.raises(ConfigError, match="is missing from the environment"):
        load_settings(
            {
                "MBTA_API_KEY": "asdfasdfasdf",
                "DATABASE_URL": "     ",
            }
        )


@pytest.mark.parametrize("value", ["0", "-1", "-1000"])
def test_non_positive_integer_poll_intervals_throw(value):
    with pytest.raises(ConfigError, match="must be at least 1"):
        load_settings(
            {
                **VALID_ENV,
                "POLL_INTERVAL_SECONDS": value,
            }
        )


@pytest.mark.parametrize("value", ["1.234", "asdf", "False"])
def test_non_integer_poll_intervals_throw(value):
    with pytest.raises(ConfigError):
        load_settings(
            {
                **VALID_ENV,
                "POLL_INTERVAL_SECONDS": value,
            }
        )

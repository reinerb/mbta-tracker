import pytest

from mbta_collector.cli import run

VALID_ENV = {
    "MBTA_API_KEY": "asdfasdfasdf",
    "DATABASE_URL": "postgresql://user:s3cret-pw@localhost:5432/mbta",
}


def test_run_with_valid_environment_exits_with_0(capsys: pytest.CaptureFixture[str]):
    exit_code = run(VALID_ENV)
    captured = capsys.readouterr()

    assert exit_code == 0
    assert "Loaded " in captured.out
    assert not captured.err


def test_run_with_invalid_environment_exits_with_1(capsys: pytest.CaptureFixture[str]):
    exit_code = run({})
    captured = capsys.readouterr()

    assert exit_code == 1
    assert not captured.out
    assert "MBTA_API_KEY" in captured.err


def test_run_does_not_print_secrets(capsys: pytest.CaptureFixture[str]):
    run(VALID_ENV)
    captured = capsys.readouterr()

    assert "asdfasdfasdf" not in captured.out
    assert "asdfasdfasdf" not in captured.err
    assert "s3cret-pw" not in captured.out
    assert "s3cret-pw" not in captured.err

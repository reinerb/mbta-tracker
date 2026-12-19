import pytest


def test_import_mbta_collector_works():
    import mbta_collector

    assert mbta_collector.__name__ == "mbta_collector"


def test_mbta_collector_main_logs_to_console(capsys: pytest.CaptureFixture[str]):
    from mbta_collector import main

    main()
    captured = capsys.readouterr()
    assert captured.out == "Hello from mbta-collector!\n"

import pytest

from views import invert_direction, title_for


def test_invert_direction():
    assert invert_direction(0) == 1
    assert invert_direction(1) == 0


def test_title_for():
    assert title_for(0) == "Outbound"
    assert title_for(1) == "Inbound"


def test_inverting_direction_changes_title():
    assert title_for(invert_direction(0)) == "Inbound"
    assert title_for(invert_direction(1)) == "Outbound"


@pytest.mark.parametrize("direction", [2, -1])
def test_inverting_invalid_direction_raises_value_error(direction):
    with pytest.raises(ValueError):
        invert_direction(direction)


@pytest.mark.parametrize("direction", [2, -1])
def test_title_for_invalid_direction_raises_value_error(direction):
    with pytest.raises(ValueError):
        title_for(direction)

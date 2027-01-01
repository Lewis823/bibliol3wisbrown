from datetime import date

import pytest

from bibliotech import parse_date


def test_valid_date_is_parsed():
    assert parse_date("2026-10-21") == date(2026, 10, 21)


@pytest.mark.parametrize("text", ["2026-13-01", "21/10/2026", ""])
def test_invalid_date_raises_value_error(text):
    with pytest.raises(ValueError):
        parse_date(text)

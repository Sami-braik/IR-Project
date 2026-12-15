import pytest
from datetime import datetime
from app.utils.date_utils import parse_reuters_date


def test_parse_reuters_date_with_fractional_seconds():
    assert parse_reuters_date("26-FEB-1987 15:01:01.79") == datetime(1987, 2, 26, 15, 1, 1)


def test_parse_reuters_date_without_fractional_seconds():
    assert parse_reuters_date("26-FEB-1987 15:01:01") == datetime(1987, 2, 26, 15, 1, 1)


def test_invalid_time_falls_back_to_midnight():
    assert parse_reuters_date("26-FEB-1987 99:99:99") == datetime(1987, 2, 26)


def test_invalid_date_raises_value_error():
    with pytest.raises(ValueError):
        parse_reuters_date("31-FOO-1987 15:01:01")

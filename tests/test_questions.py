import pytest

from evaluation.check_questions import parse_time


@pytest.mark.parametrize("text, seconds", [("05:45", 345), ("0:09", 9), ("1:02:03", 3723), (" 12:00 ", 720)])
def test_parse_time_accepts_clock_times(text, seconds):
    assert parse_time(text) == seconds


@pytest.mark.parametrize("text", ["", "5", "5:7", "05:75", "abc", "05:45:"])
def test_parse_time_rejects_everything_else(text):
    assert parse_time(text) is None

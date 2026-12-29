import pytest
from samples import FIELDS, INVALID_LINES, LINE

from loglens.backend import resolve
from loglens.errors import LogParseError
from loglens.generator import generate_lines


@pytest.fixture
def parse_line(implementation):
    return implementation("parse_line")


def test_valid_line(parse_line):
    assert parse_line(LINE) == FIELDS


def test_timezone_is_applied(parse_line):
    assert parse_line(LINE.replace("+0000", "+0230"))[1] == FIELDS[1] - 9000


def test_message_may_contain_quotes(parse_line):
    assert parse_line(LINE.replace("du", '"du"'))[-1] == 'Échec "du" service'


@pytest.mark.parametrize("line", INVALID_LINES)
def test_invalid_line(parse_line, line):
    with pytest.raises(LogParseError):
        parse_line(line)


def test_matches_reference(parse_line):
    reference = resolve("parse_line", "python")
    for line in generate_lines(500, seed=3):
        if not line.startswith("corrupted"):
            assert parse_line(line) == reference(line)

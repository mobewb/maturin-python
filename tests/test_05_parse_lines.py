import pytest
from samples import FIELDS, INVALID_LINES, LINE, fields_of

from loglens.backend import resolve
from loglens.generator import generate_lines


def test_entry_exposes_its_fields(implementation):
    entry = implementation("LogEntry")(*FIELDS)
    assert fields_of(entry) == FIELDS
    assert entry.is_error


def test_entry_below_500_is_not_an_error(implementation):
    entry = implementation("LogEntry")(*FIELDS[:4], 499, *FIELDS[5:])
    assert not entry.is_error


def test_entry_is_immutable(implementation):
    entry = implementation("LogEntry")(*FIELDS)
    with pytest.raises(AttributeError):
        entry.status = 200


def test_entries_compare_by_value(implementation):
    entry_type = implementation("LogEntry")
    assert entry_type(*FIELDS) == entry_type(*FIELDS)
    assert entry_type(*FIELDS) != entry_type("127.0.0.1", *FIELDS[1:])


def test_invalid_lines_are_counted(implementation):
    entries, rejected = implementation("parse_lines")([LINE, *INVALID_LINES, LINE])
    assert [fields_of(entry) for entry in entries] == [FIELDS, FIELDS]
    assert rejected == len(INVALID_LINES)


def test_matches_reference(implementation):
    lines = list(generate_lines(1000, seed=5))
    entries, rejected = implementation("parse_lines")(lines)
    expected, expected_rejected = resolve("parse_lines", "python")(lines)
    assert [fields_of(entry) for entry in entries] == [fields_of(entry) for entry in expected]
    assert rejected == expected_rejected

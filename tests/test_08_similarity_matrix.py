import pytest

from loglens.backend import resolve
from loglens.generator import generate_error_messages


@pytest.fixture
def similarity_matrix(implementation):
    return implementation("similarity_matrix")


def test_empty(similarity_matrix):
    assert similarity_matrix([]) == []


def test_known_matrix(similarity_matrix):
    matrix = similarity_matrix(["abcd", "abcx", ""])
    assert matrix == [
        pytest.approx([1.0, 0.75, 0.0]),
        pytest.approx([0.75, 1.0, 0.0]),
        pytest.approx([0.0, 0.0, 1.0]),
    ]


def test_matches_reference(similarity_matrix):
    messages = generate_error_messages(40, seed=8)
    expected = resolve("similarity_matrix", "python")(messages)
    actual = similarity_matrix(messages)
    assert len(actual) == len(expected)
    for row, expected_row in zip(actual, expected, strict=True):
        assert row == pytest.approx(expected_row)

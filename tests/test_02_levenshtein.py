import random

import pytest

from loglens.backend import resolve


@pytest.fixture
def levenshtein(implementation):
    return implementation("levenshtein")


@pytest.mark.parametrize(
    ("a", "b", "expected"),
    [
        ("", "", 0),
        ("", "abc", 3),
        ("kitten", "sitting", 3),
        ("flaw", "lawn", 2),
        ("été", "ete", 2),
        ("🦀", "", 1),
        ("🦀 rust", "🐍 rust", 1),
    ],
)
def test_known_distances(levenshtein, a, b, expected):
    assert levenshtein(a, b) == expected
    assert levenshtein(b, a) == expected


def test_matches_reference(levenshtein):
    rng = random.Random(2)
    reference = resolve("levenshtein", "python")
    for _ in range(300):
        a, b = ("".join(rng.choices("abcé", k=rng.randint(0, 15))) for _ in range(2))
        assert levenshtein(a, b) == reference(a, b)

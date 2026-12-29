import random

import pytest

from loglens.backend import resolve


@pytest.fixture
def aggregate_by(implementation):
    return implementation("aggregate_by")


def test_empty(aggregate_by):
    assert aggregate_by([]) == {}


def test_known_groups(aggregate_by):
    rows = [("/a", 1.5, False), ("/é", 4.0, True), ("/a", 2.5, True)]
    assert aggregate_by(rows) == {"/a": (2, 1, 4.0, 2.5), "/é": (1, 1, 4.0, 4.0)}


def test_matches_reference(aggregate_by):
    rng = random.Random(4)
    rows = [(rng.choice("abcdef"), rng.random() * 100, rng.random() < 0.2) for _ in range(2000)]
    expected = resolve("aggregate_by", "python")(rows)
    actual = aggregate_by(rows)
    assert actual.keys() == expected.keys()
    for key, totals in expected.items():
        assert actual[key] == pytest.approx(totals)

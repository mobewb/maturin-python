import random

import pytest

from loglens.backend import resolve


@pytest.fixture
def percentiles(implementation):
    return implementation("percentiles")


@pytest.mark.parametrize(
    ("values", "qs", "expected"),
    [
        ([3.0], [0, 50, 100], [3.0, 3.0, 3.0]),
        ([4.0, 1.0, 3.0, 2.0], [0, 50, 100], [1.0, 2.5, 4.0]),
        ([10.0, 20.0], [25], [12.5]),
        ([1.0, 2.0], [], []),
        ([-1.5, 1.5], [50], [0.0]),
    ],
)
def test_known_values(percentiles, values, qs, expected):
    assert percentiles(values, qs) == pytest.approx(expected)


@pytest.mark.parametrize(
    ("values", "qs"),
    [
        ([], [50]),
        ([1.0, float("nan")], [50]),
        ([1.0], [-1]),
        ([1.0], [101]),
        ([1.0], [float("nan")]),
    ],
)
def test_invalid_input(percentiles, values, qs):
    with pytest.raises(ValueError):
        percentiles(values, qs)


def test_input_is_not_modified(percentiles):
    values = [3.0, 1.0, 2.0]
    percentiles(values, [50])
    assert values == [3.0, 1.0, 2.0]


def test_matches_reference(percentiles):
    rng = random.Random(1)
    values = [rng.lognormvariate(3, 1) for _ in range(5000)]
    qs = [0, 12.5, 50, 90, 99, 99.9, 100]
    assert percentiles(values, qs) == pytest.approx(resolve("percentiles", "python")(values, qs))

import pytest

from loglens.backend import resolve
from loglens.generator import generate_error_messages


@pytest.fixture
def cluster_messages(implementation):
    return implementation("cluster_messages")


@pytest.mark.parametrize(
    ("messages", "threshold", "expected"),
    [
        ([], 0.5, []),
        (["", ""], 1.0, [[0, 1]]),
        (["abcd", "abcx", "zzzz", "abcd"], 0.75, [[0, 1, 3], [2]]),
        (["abcd", "abcx"], 0.76, [[0], [1]]),
        (["a", "b"], 0.0, [[0, 1]]),
        (["été", "ete"], 0.3, [[0, 1]]),
    ],
)
def test_known_clusters(cluster_messages, messages, threshold, expected):
    assert cluster_messages(messages, threshold) == expected


@pytest.mark.parametrize("threshold", [0.5, 0.75, 0.9])
def test_matches_reference(cluster_messages, threshold):
    messages = generate_error_messages(80, seed=7)
    expected = resolve("cluster_messages", "python")(messages, threshold)
    assert cluster_messages(messages, threshold) == expected

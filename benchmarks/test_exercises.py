"""Un benchmark par exercice. Le numéro du groupe relie la mesure à MIGRATION.md."""

import random

import pytest

from loglens.backend import resolve
from loglens.errors import NotMigratedError
from loglens.generator import generate_error_messages, generate_lines


@pytest.fixture(params=["python", "rust"])
def implementation(request, benchmark):
    benchmark.extra_info["backend"] = request.param

    def get(name):
        try:
            return resolve(name, request.param)
        except NotMigratedError as error:
            pytest.skip(str(error))

    return get


@pytest.fixture(scope="module")
def lines():
    return list(generate_lines(10_000))


@pytest.mark.benchmark(group="01")
def test_percentiles(benchmark, implementation):
    rng = random.Random(1)
    values = [rng.lognormvariate(3, 1) for _ in range(200_000)]
    benchmark(implementation("percentiles"), values, [50, 90, 95, 99])


@pytest.mark.benchmark(group="02")
def test_levenshtein(benchmark, implementation):
    a, b = generate_error_messages(2, seed=1)
    benchmark(implementation("levenshtein"), a, b)


@pytest.mark.benchmark(group="03")
def test_parse_line(benchmark, implementation, lines):
    benchmark(implementation("parse_line"), lines[0])


@pytest.mark.benchmark(group="04")
def test_aggregate_by(benchmark, implementation):
    rng = random.Random(4)
    paths = [f"/api/resource/{number}" for number in range(50)]
    rows = [(rng.choice(paths), rng.random() * 100, rng.random() < 0.05) for _ in range(100_000)]
    benchmark(implementation("aggregate_by"), rows)


@pytest.mark.benchmark(group="05")
def test_parse_lines(benchmark, implementation, lines):
    benchmark(implementation("parse_lines"), lines)


@pytest.mark.benchmark(group="06")
def test_log_reader(benchmark, implementation, lines, tmp_path):
    path = tmp_path / "access.log"
    path.write_text("\n".join(lines), encoding="utf-8")
    reader_type = implementation("LogReader")
    benchmark(lambda: sum(1 for _ in reader_type(path)))


@pytest.mark.benchmark(group="07")
def test_cluster_messages(benchmark, implementation):
    benchmark(implementation("cluster_messages"), generate_error_messages(200), 0.75)


@pytest.mark.benchmark(group="08")
def test_similarity_matrix(benchmark, implementation):
    benchmark(implementation("similarity_matrix"), generate_error_messages(60))

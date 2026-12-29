import os
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

from loglens.backend import resolve
from loglens.levels import normalize_level

QUANTILES = (50, 90, 95, 99)
# Le regroupement compare les messages deux à deux : on borne son coût, et le rapport l'indique.
MAX_CLUSTERED_MESSAGES = 1000
MAX_COMPARED_CLUSTERS = 30


@dataclass(frozen=True)
class PathStats:
    path: str
    count: int
    errors: int
    mean_ms: float
    max_ms: float


@dataclass(frozen=True)
class ErrorCluster:
    example: str
    count: int
    # Ressemblance avec le groupe le plus proche, parmi les groupes comparés.
    nearest: float


@dataclass(frozen=True)
class Report:
    entries: int
    rejected: int
    levels: dict[str, int]
    percentiles_ms: dict[str, float]
    paths: list[PathStats]
    errors: int
    clustered_errors: int
    cluster_count: int
    top_clusters: list[ErrorCluster]


def analyze_file(path: str | os.PathLike[str], threshold: float) -> Report:
    reader = resolve("LogReader")(path)
    entries = list(reader)
    return build_report(entries, reader.rejected, threshold)


def analyze_lines(lines: Iterable[str], threshold: float) -> Report:
    entries, rejected = resolve("parse_lines")(list(lines))
    return build_report(entries, rejected, threshold)


def build_report(entries: list[Any], rejected: int, threshold: float) -> Report:
    levels = Counter(normalize_level(entry.level) for entry in entries)
    durations = [entry.duration_ms for entry in entries]
    values = resolve("percentiles")(durations, QUANTILES) if durations else []
    errors = [entry.message for entry in entries if entry.is_error]
    clustered = errors[:MAX_CLUSTERED_MESSAGES]
    clusters = resolve("cluster_messages")(clustered, threshold)
    return Report(
        entries=len(entries),
        rejected=rejected,
        levels=dict(sorted(levels.items())),
        percentiles_ms={f"p{q}": value for q, value in zip(QUANTILES, values, strict=False)},
        paths=summarize_paths(entries),
        errors=len(errors),
        clustered_errors=len(clustered),
        cluster_count=len(clusters),
        top_clusters=summarize_clusters(clustered, clusters),
    )


def summarize_paths(entries: list[Any]) -> list[PathStats]:
    rows = [(entry.path, entry.duration_ms, entry.is_error) for entry in entries]
    groups = resolve("aggregate_by")(rows)
    return [
        PathStats(path, count, errors, total / count, longest)
        for path, (count, errors, total, longest) in sorted(
            groups.items(), key=lambda item: (-item[1][0], item[0])
        )
    ]


def summarize_clusters(messages: list[str], clusters: list[list[int]]) -> list[ErrorCluster]:
    largest = sorted(clusters, key=lambda cluster: (-len(cluster), cluster[0]))
    largest = largest[:MAX_COMPARED_CLUSTERS]
    examples = [messages[cluster[0]] for cluster in largest]
    matrix = resolve("similarity_matrix")(examples)
    return [
        ErrorCluster(
            example=example,
            count=len(cluster),
            nearest=max((value for j, value in enumerate(matrix[i]) if j != i), default=0.0),
        )
        for i, (example, cluster) in enumerate(zip(examples, largest, strict=True))
    ]


def format_report(report: Report) -> str:
    lines = [f"Entrées : {report.entries} valides, {report.rejected} rejetées", "", "Niveaux"]
    lines += [f"  {level:<10} {count:>8}" for level, count in report.levels.items()]
    lines += ["", "Durées"]
    lines += [f"  {name:<10} {value:>8.1f} ms" for name, value in report.percentiles_ms.items()]
    lines += ["", f"  {'Chemin':<16} {'Nombre':>8} {'Erreurs':>8} {'Moy. ms':>9} {'Max ms':>9}"]
    lines += [
        f"  {p.path:<16} {p.count:>8} {p.errors:>8} {p.mean_ms:>9.1f} {p.max_ms:>9.1f}"
        for p in report.paths
    ]
    lines += [
        "",
        f"Erreurs : {report.cluster_count} groupes "
        f"({report.clustered_errors} messages analysés sur {report.errors})",
    ]
    lines += [
        f"  {c.count:>5} x {c.example}  (groupe le plus proche : {c.nearest:.0%})"
        for c in report.top_clusters[:10]
    ]
    return "\n".join(lines)

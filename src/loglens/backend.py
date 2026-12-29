"""Choisit, élément par élément, l'implémentation Python ou Rust.

`LOGLENS_BACKEND` vaut `auto` (Rust si disponible, sinon Python), `python` ou `rust`.
"""

import os
from importlib import import_module
from types import ModuleType
from typing import Any

from loglens._python import aggregate, cluster, parser, reader, similarity, stats
from loglens.errors import NotMigratedError

NATIVE_MODULE = "loglens._native"
MODES = ("auto", "python", "rust")

PYTHON: dict[str, Any] = {
    "percentiles": stats.percentiles,
    "levenshtein": similarity.levenshtein,
    "parse_line": parser.parse_line,
    "aggregate_by": aggregate.aggregate_by,
    "LogEntry": parser.LogEntry,
    "parse_lines": parser.parse_lines,
    "LogReader": reader.LogReader,
    "cluster_messages": cluster.cluster_messages,
    "similarity_matrix": similarity.similarity_matrix,
}


def load_native() -> ModuleType | None:
    """Renvoie le module Rust, ou `None` s'il n'est pas compilé."""
    try:
        return import_module(NATIVE_MODULE)
    except ModuleNotFoundError as error:
        # Un module compilé mais défectueux doit échouer bruyamment, pas être masqué.
        if error.name != NATIVE_MODULE:
            raise
        return None


def resolve(name: str, mode: str | None = None) -> Any:
    """Renvoie l'implémentation de `name` selon `mode` ou `LOGLENS_BACKEND`."""
    reference = PYTHON[name]
    mode = mode or os.environ.get("LOGLENS_BACKEND", "auto")
    if mode not in MODES:
        raise ValueError(f"LOGLENS_BACKEND must be one of {', '.join(MODES)}, got {mode!r}")
    if mode == "python":
        return reference

    implementation = getattr(load_native(), name, None)
    if implementation is not None:
        return implementation
    if mode == "rust":
        raise NotMigratedError(f"{name} is not available in {NATIVE_MODULE}")
    return reference

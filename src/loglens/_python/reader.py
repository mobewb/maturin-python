import os
from typing import Self

from loglens._python.parser import LogEntry, parse_line
from loglens.errors import LogParseError


# MATURIN-06 : à migrer en Rust, voir MIGRATION.md#06
class LogReader:
    """Itère sur les entrées valides d'un fichier sans le charger entièrement en mémoire.

    Les lignes invalides sont ignorées et comptées dans `rejected`.
    """

    def __init__(self, path: str | os.PathLike[str]) -> None:
        self.rejected = 0
        # Fermé par __next__ en fin de fichier.
        self._file = open(path, encoding="utf-8", errors="replace", newline="\n")

    def __iter__(self) -> Self:
        return self

    def __next__(self) -> LogEntry:
        if self._file.closed:
            raise StopIteration
        for line in self._file:
            try:
                return LogEntry(*parse_line(line.removesuffix("\n").removesuffix("\r")))
            except LogParseError:
                self.rejected += 1
        self._file.close()
        raise StopIteration

import re
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime

from loglens.errors import LogParseError

type Fields = tuple[str, int, str, str, int, int, float, str, str]

# Classes de caractères explicites : `\d` et `\S` n'ont pas le même sens dans tous les moteurs.
LINE_PATTERN = re.compile(
    r"([0-9.]+) - - "
    r"\[([0-9]{2}/[A-Z][a-z]{2}/[1-9][0-9]{3}:[0-9]{2}:[0-9]{2}:[0-5][0-9] [+-][0-9]{4})\] "
    r'"([A-Z]+) ([^ "]+) HTTP/[0-9.]+" '
    r"([0-9]{3}) ([0-9]{1,15}) ([0-9]{1,9}\.[0-9]{1,6}) "
    r'([A-Za-z]+) "([^\n]*)"'
)
TIMESTAMP_FORMAT = "%d/%b/%Y:%H:%M:%S %z"


# MATURIN-03 : à migrer en Rust, voir MIGRATION.md#03
def parse_line(line: str) -> Fields:
    """Découpe une ligne, ou lève `LogParseError` si elle est invalide.

    Champs : ip, timestamp Unix, méthode, chemin, statut, taille, durée en ms, niveau, message.
    """
    match = LINE_PATTERN.fullmatch(line)
    if match is None:
        raise LogParseError("line does not match the log format")
    ip, raw_time, method, path, status, size, duration, level, message = match.groups()
    try:
        timestamp = int(datetime.strptime(raw_time, TIMESTAMP_FORMAT).timestamp())
    except ValueError as error:
        raise LogParseError("invalid timestamp") from error
    return ip, timestamp, method, path, int(status), int(size), float(duration), level, message


# MATURIN-05 : à migrer en Rust avec parse_lines, voir MIGRATION.md#05
@dataclass(frozen=True, slots=True)
class LogEntry:
    ip: str
    timestamp: int
    method: str
    path: str
    status: int
    size: int
    duration_ms: float
    level: str
    message: str

    @property
    def is_error(self) -> bool:
        return self.status >= 500


# MATURIN-05 : à migrer en Rust avec LogEntry, voir MIGRATION.md#05
def parse_lines(lines: Iterable[str]) -> tuple[list[LogEntry], int]:
    """Découpe un lot de lignes et renvoie les entrées valides et le nombre de lignes rejetées."""
    entries = []
    rejected = 0
    for line in lines:
        try:
            entries.append(LogEntry(*parse_line(line)))
        except LogParseError:
            rejected += 1
    return entries, rejected

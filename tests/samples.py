LINE = (
    '10.0.0.1 - - [01/Jan/2026:00:00:10 +0000] "GET /api/users HTTP/1.1" '
    '500 1234 12.345 ERROR "Échec du service"'
)
FIELDS = (
    "10.0.0.1",
    1767225610,
    "GET",
    "/api/users",
    500,
    1234,
    12.345,
    "ERROR",
    "Échec du service",
)
INVALID_LINES = [
    "",
    "corrupted entry",
    LINE + " trailing",
    LINE + "\n",
    " " + LINE,
    LINE.replace("500 1234", "abc 1234"),
    LINE.replace("500 1234", "٥٠٠ 1234"),
    LINE.replace("01/Jan", "31/Feb"),
    LINE.replace("Jan", "Foo"),
    LINE.replace(":00:00:10", ":25:00:10"),
    LINE.replace("+0000", "+2400"),
]
ATTRIBUTES = (
    "ip",
    "timestamp",
    "method",
    "path",
    "status",
    "size",
    "duration_ms",
    "level",
    "message",
)


def fields_of(entry) -> tuple:
    return tuple(getattr(entry, name) for name in ATTRIBUTES)

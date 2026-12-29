"""Génère des logs synthétiques : une même graine donne toujours le même fichier."""

import random
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

START = datetime(2026, 1, 1, tzinfo=UTC)
METHODS = ("GET", "GET", "GET", "POST", "PUT", "DELETE")
PATHS = ("/", "/login", "/api/users", "/api/orders", "/api/products", "/api/search", "/health")
SERVICES = ("payments", "inventory", "sessions", "catalog", "notifications")
ERROR_TEMPLATES = (
    "Timeout after {number} ms while calling service {service}",
    "Connection refused by {service} on port {number}",
    "Échec de validation du jeton pour l'utilisateur {number}",
    "Deadlock detected in table {service}, transaction {number} rolled back",
    "Unexpected null value in field {service}_id at offset {number}",
)
MALFORMED_RATE = 0.01
ERROR_RATE = 0.05
WARNING_RATE = 0.10


def generate_error_message(rng: random.Random) -> str:
    template = rng.choice(ERROR_TEMPLATES)
    return template.format(number=rng.randint(1000, 99999), service=rng.choice(SERVICES))


def generate_line(rng: random.Random, moment: datetime) -> str:
    if rng.random() < MALFORMED_RATE:
        return f"corrupted entry {rng.getrandbits(64):016x}"

    draw = rng.random()
    if draw < ERROR_RATE:
        status, level = rng.choice((500, 502, 503)), rng.choice(("ERROR", "err", "FATAL"))
        message = generate_error_message(rng)
    elif draw < ERROR_RATE + WARNING_RATE:
        status, level = rng.choice((400, 401, 404)), rng.choice(("WARN", "warning"))
        message = "Client request rejected"
    else:
        status, level, message = 200, "INFO", "Request completed"

    ip = ".".join(str(rng.randint(1, 254)) for _ in range(4))
    return (
        f"{ip} - - [{moment:%d/%b/%Y:%H:%M:%S %z}] "
        f'"{rng.choice(METHODS)} {rng.choice(PATHS)} HTTP/1.1" '
        f"{status} {rng.randint(100, 50_000)} {rng.lognormvariate(3, 1):.3f} "
        f'{level} "{message}"'
    )


def generate_lines(count: int, seed: int = 42) -> Iterator[str]:
    rng = random.Random(seed)
    moment = START
    for _ in range(count):
        moment += timedelta(seconds=rng.randint(0, 5))
        yield generate_line(rng, moment)


def generate_error_messages(count: int, seed: int = 42) -> list[str]:
    rng = random.Random(seed)
    return [generate_error_message(rng) for _ in range(count)]

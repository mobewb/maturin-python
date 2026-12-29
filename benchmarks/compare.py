"""Compare les temps Python et Rust du dernier `mise run bench`."""

import json
import sys
from pathlib import Path

RESULTS = Path(".benchmarks/latest.json")
# Gains indicatifs, fixés sous ceux de la branche `solutions` mesurés sur un Mac Apple Silicon.
GOALS = {"01": 4, "02": 30, "03": 2, "04": 1.5, "05": 2.5, "06": 2.5, "07": 30, "08": 100}


def format_time(seconds: float) -> str:
    for unit, factor in (("s", 1), ("ms", 1e3), ("µs", 1e6)):
        if seconds * factor >= 1:
            return f"{seconds * factor:.1f} {unit}"
    return f"{seconds * 1e9:.0f} ns"


def main() -> int:
    if not RESULTS.exists():
        print("Aucune mesure : lance d'abord `mise run bench`.", file=sys.stderr)
        return 1

    medians: dict[str, dict[str, float]] = {}
    names = {}
    for bench in json.loads(RESULTS.read_text())["benchmarks"]:
        group = bench["group"]
        names[group] = bench["name"].removeprefix("test_").split("[")[0]
        medians.setdefault(group, {})[bench["extra_info"]["backend"]] = bench["stats"]["median"]

    print(f"{'#':<3} {'Exercice':<20} {'Python':>10} {'Rust':>10} {'Gain':>8} {'Objectif':>9}")
    for group, times in sorted(medians.items()):
        python, rust = times["python"], times.get("rust")
        row = f"{group:<3} {names[group]:<20} {format_time(python):>10}"
        if rust is None:
            print(f"{row} {'-':>10} {'-':>8} {f'x{GOALS[group]}':>9}  à migrer")
            continue
        gain = python / rust
        verdict = "atteint" if gain >= GOALS[group] else "pas encore"
        print(
            f"{row} {format_time(rust):>10} {f'x{gain:.1f}':>8} {f'x{GOALS[group]}':>9}  {verdict}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())

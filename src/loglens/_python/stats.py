import math
from collections.abc import Sequence


# MATURIN-01 : à migrer en Rust, voir MIGRATION.md#01
def percentiles(values: Sequence[float], qs: Sequence[float]) -> list[float]:
    """Calcule les percentiles `qs` (de 0 à 100) avec interpolation linéaire."""
    if not values:
        raise ValueError("values must not be empty")
    if any(math.isnan(value) for value in values):
        raise ValueError("values must not contain NaN")

    ordered = sorted(values)
    result = []
    for q in qs:
        if not 0 <= q <= 100:
            raise ValueError("percentile must be between 0 and 100")
        position = (len(ordered) - 1) * q / 100
        lower = math.floor(position)
        upper = math.ceil(position)
        low, high = ordered[lower], ordered[upper]
        result.append(low + (high - low) * (position - lower))
    return result

from collections.abc import Sequence

type Row = tuple[str, float, bool]
type Totals = tuple[int, int, float, float]


# MATURIN-04 : à migrer en Rust, voir MIGRATION.md#04
def aggregate_by(rows: Sequence[Row]) -> dict[str, Totals]:
    """Agrège des lignes `(clé, durée, est_une_erreur)`.

    Renvoie par clé `(nombre, erreurs, durée totale, durée maximale)`. L'ordre des clés n'est pas
    garanti.
    """
    groups: dict[str, Totals] = {}
    for key, duration, is_error in rows:
        count, errors, total, longest = groups.get(key, (0, 0, 0.0, 0.0))
        groups[key] = (count + 1, errors + is_error, total + duration, max(longest, duration))
    return groups

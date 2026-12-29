from collections.abc import Sequence


# MATURIN-02 : à migrer en Rust, voir MIGRATION.md#02
def levenshtein(a: str, b: str) -> int:
    """Nombre minimal d'insertions, suppressions et substitutions pour passer de `a` à `b`."""
    if a == b:
        return 0
    if len(a) < len(b):
        a, b = b, a

    previous = list(range(len(b) + 1))
    for i, char_a in enumerate(a, start=1):
        current = [i]
        for j, char_b in enumerate(b, start=1):
            if char_a == char_b:
                current.append(previous[j - 1])
            else:
                current.append(1 + min(previous[j - 1], previous[j], current[j - 1]))
        previous = current
    return previous[-1]


def similarity(a: str, b: str) -> float:
    """Ressemblance entre 0 (rien en commun) et 1 (chaînes identiques)."""
    longest = max(len(a), len(b))
    if longest == 0:
        return 1.0
    return 1.0 - levenshtein(a, b) / longest


# MATURIN-08 : à migrer en Rust, voir MIGRATION.md#08
def similarity_matrix(messages: Sequence[str]) -> list[list[float]]:
    """Matrice symétrique des ressemblances entre tous les messages."""
    size = len(messages)
    matrix = [[1.0] * size for _ in range(size)]
    for i in range(size):
        for j in range(i + 1, size):
            matrix[i][j] = matrix[j][i] = similarity(messages[i], messages[j])
    return matrix

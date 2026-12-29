from collections.abc import Sequence

from loglens._python.similarity import similarity


# MATURIN-07 : à migrer en Rust, voir MIGRATION.md#07
def cluster_messages(messages: Sequence[str], threshold: float) -> list[list[int]]:
    """Regroupe les messages proches et renvoie leurs indices.

    Le premier message d'un groupe le représente. Chaque message rejoint le premier groupe dont le
    représentant lui ressemble au moins à `threshold`, sinon il crée un nouveau groupe.
    """
    clusters: list[list[int]] = []
    for index, message in enumerate(messages):
        for cluster in clusters:
            if similarity(messages[cluster[0]], message) >= threshold:
                cluster.append(index)
                break
        else:
            clusters.append([index])
    return clusters

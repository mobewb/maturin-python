# loglens

Un analyseur de logs web écrit en Python pur, conçu pour apprendre [maturin](https://www.maturin.rs/)
et [PyO3](https://pyo3.rs/latest/). Tout fonctionne déjà : ton travail est de réécrire en Rust les
parties lentes, une par une, sans changer les résultats.

Les consignes sont dans **[MIGRATION.md](MIGRATION.md)**.

## Démarrer

Il faut [mise](https://mise.jdx.dev/), qui installe Python et uv.

```sh
mise trust
mise run install
mise run generate   # crée data/access.log
mise run analyze
```

L'analyse lit aussi l'entrée standard : `cat data/access.log | uv run loglens analyze -`.

## Commandes

| Commande | Rôle |
|---|---|
| `mise run test` | Vérifie les backends Python et Rust (Rust est ignoré tant que rien n'est migré) |
| `mise run compare` | Mesure Python et Rust, puis affiche les gains et les objectifs |
| `mise run flame` | Profile l'analyse, à ouvrir dans [speedscope](https://www.speedscope.app) |
| `mise run lint` | Vérifie le style |

## Organisation

```
src/loglens/
  _python/      implémentations de référence, avec les marqueurs MATURIN-XX
  backend.py    choisit Python ou Rust pour chaque fonction
  report.py     assemble le rapport
  generator.py  crée les logs synthétiques
tests/          un fichier par exercice, exécuté sur les deux backends
benchmarks/     une mesure par exercice
```

Dès qu'une fonction existe dans `loglens._native`, elle remplace la version Python. La variable
`LOGLENS_BACKEND` permet de forcer le choix :

- `auto` (défaut) : Rust si la fonction est migrée, sinon Python ;
- `python` : toujours Python ;
- `rust` : toujours Rust, avec une erreur si une fonction utilisée n'est pas migrée.

## Branches

- `dev` : le projet Python et les consignes, sans aucune ligne de Rust.
- `solutions` : une solution possible, avec un commit par exercice.

Les gains obtenus et les diffs sont dans [RAPPORT.md](RAPPORT.md).

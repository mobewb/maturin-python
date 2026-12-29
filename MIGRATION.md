# Guide de migration vers Rust

Chaque partie à migrer porte un marqueur dans le code Python :

```sh
grep -rn "MATURIN-" src/
```

| # | À migrer | Ce que tu apprends | Objectif |
|---|---|---|---|
| [00](#00) | rien, mise en place | maturin, module natif | `ping()` répond |
| [01](#01) | `percentiles` | fonctions, conversion des listes | x4 |
| [02](#02) | `levenshtein` | chaînes et Unicode | x30 |
| [03](#03) | `parse_line` | erreurs et exceptions | x2 |
| [04](#04) | `aggregate_by` | dictionnaires, coût des copies | x1.5 |
| [05](#05) | `LogEntry`, `parse_lines` | classes, traitement par lot | x2.5 |
| [06](#06) | `LogReader` | itérateurs, fichiers | x2.5 |
| [07](#07) | `cluster_messages` | libération du GIL | x30 |
| [08](#08) | `similarity_matrix` | parallélisme avec rayon | x100 |

Les objectifs sont indicatifs. Ils sont fixés sous les gains de la branche `solutions`, mesurés sur
un Mac Apple Silicon. Le 08 dépend beaucoup du nombre de cœurs.

## La boucle de travail

1. **Repérer** : `mise run flame` montre où passe le temps, donc ce qui mérite d'être migré.
2. **Migrer** : écris la fonction en Rust et ajoute-la au module `_native`, avec le même nom.
3. **Vérifier** : les tests de l'exercice ne sont plus ignorés et doivent passer.
4. **Mesurer** : `mise run compare` affiche le gain obtenu.

Ne modifie pas `_python/` : c'est la référence des tests et des mesures.

### Lire le flame graph

Dépose `profiles/analyze.speedscope.json` sur [speedscope](https://www.speedscope.app). La largeur
d'un bloc est le temps passé dedans, et les blocs empilés sont les appels imbriqués. La vue
« Left Heavy » regroupe les appels identiques.

pyinstrument ne voit pas l'intérieur du code Rust. Pour cela, tu peux essayer
[samply](https://github.com/mstange/samply), avec `debug = true` dans `[profile.release]` :

```sh
samply record .venv/bin/python -m loglens.cli analyze data/access.log
```

### Pourquoi `analyze` n'accélère pas tout de suite

Migrer `levenshtein` ne change presque rien à `mise run analyze` : `cluster_messages` reste en
Python et continue d'appeler la version Python. De même, `parse_line` ne sert à l'analyse qu'à
travers `LogReader`. C'est une leçon centrale : **migre la boucle, pas seulement la fonction appelée
dans la boucle**. Les exercices 02 et 03 fournissent les briques, 06 et 07 en récoltent les gains.

<a id="00"></a>
## 00 - Mettre en place maturin

Le projet est construit par `uv_build`. Il faut passer à maturin et créer un module natif importable
sous le nom `loglens._native`, avec une première fonction :

```rust
#[pyfunction]
fn ping() -> &'static str
```

**Étapes**

1. Ajouter Rust à `mise.toml`, et maturin aux dépendances de développement.
2. Créer un crate `rust/` de type `cdylib`, avec la dépendance `pyo3`.
3. Remplacer le `build-system` de `pyproject.toml` et configurer `[tool.maturin]`.
4. Déclarer le `#[pymodule]` et y exposer `ping`.

**À apprendre**

- [Structure d'un projet mixte Python et Rust](https://www.maturin.rs/project_layout.html)
- [Premiers pas avec PyO3](https://pyo3.rs/latest/getting-started.html)
- [Modules Python en Rust](https://pyo3.rs/latest/module.html)

**Pièges**

- Le nom de la bibliothèque dans `Cargo.toml`, celui du `#[pymodule]` et la fin de `module-name`
  doivent tous être `_native`.
- `maturin develop` compile sans optimisation. Mesure toujours avec `maturin develop --release`.
- Par défaut, `uv run` ne voit pas les changements dans tes fichiers `.rs`.
- Le module compilé (`src/loglens/_native*.so`) est ignoré par git et survit donc à un changement de
  branche. Supprime-le si tu reviens à du Python pur.

<details><summary>Indices</summary>

- Trois clés de `[tool.maturin]` suffisent : `manifest-path`, `module-name` et `python-source`.
- La clé [`cache-keys`](https://docs.astral.sh/uv/reference/settings/) de `[tool.uv]` accepte des
  motifs de fichiers. Avec les sources Rust dedans, `uv run` recompile tout seul, en mode release.

</details>

```sh
uv run pytest tests/test_00_setup.py
```

<a id="01"></a>
## 01 - `percentiles`

**Python :** `src/loglens/_python/stats.py` · **Objectif :** x4

```rust
#[pyfunction]
pub fn percentiles(values: Vec<f64>, qs: Vec<f64>) -> PyResult<Vec<f64>>
```

**À apprendre**

- [Fonctions exposées à Python](https://pyo3.rs/latest/function.html)
- [Correspondance des types](https://pyo3.rs/latest/conversions/tables.html)
- [Gestion des erreurs](https://pyo3.rs/latest/function/error-handling.html) : lever `ValueError`

**Pièges**

- `f64` n'implémente pas `Ord`, donc `values.sort()` ne compile pas.
- Un `q` égal à NaN doit être refusé.
- La conversion de la liste en `Vec` parcourt déjà tous les éléments : c'est le prix d'entrée en Rust.

<details><summary>Indices</summary>

- `f64::total_cmp` fournit un ordre total.
- `Vec<f64>` est une copie qui t'appartient : tu peux la trier sur place.
- Une `PyResult` se collecte : `iter.map(...).collect::<PyResult<Vec<_>>>()`.

</details>

```sh
uv run pytest tests/test_01_percentiles.py
uv run pytest benchmarks -k "percentiles"
```

<a id="02"></a>
## 02 - `levenshtein`

**Python :** `src/loglens/_python/similarity.py` · **Objectif :** x30

```rust
#[pyfunction]
pub fn levenshtein(a: &str, b: &str) -> usize
```

**À apprendre**

- `&str` emprunte le texte de la chaîne Python pendant l'appel
- La différence entre octets, `char` et caractères Python

**Pièges**

- `a.len()` compte des octets : « é » en vaut 2. Python compte des points de code.
- Accéder au n-ième caractère d'une `&str` oblige à la parcourir.

<details><summary>Indices</summary>

- Convertis d'abord en `Vec<char>`.
- Sépare le calcul, sur `&[char]`, de la fonction `#[pyfunction]` : il resservira en 07 et 08.
- Une seule ligne de la matrice suffit, si tu gardes la valeur diagonale dans une variable.

</details>

```sh
uv run pytest tests/test_02_levenshtein.py
uv run pytest benchmarks -k "levenshtein"
```

<a id="03"></a>
## 03 - `parse_line`

**Python :** `src/loglens/_python/parser.py` · **Objectif :** x2

```rust
#[pyfunction]
pub fn parse_line(
    line: &str,
) -> PyResult<(&str, i64, &str, &str, u16, u64, f64, &str, &str)>
```

**À apprendre**

- [Exceptions Python en Rust](https://pyo3.rs/latest/exception.html)
- Les crates [regex](https://docs.rs/regex/latest/regex/) et [chrono](https://docs.rs/chrono/latest/chrono/)

**Pièges**

- L'erreur doit être la classe existante `loglens.errors.LogParseError`, pas une nouvelle du même nom.
- Compiler l'expression régulière à chaque appel annulerait le gain.
- `fullmatch` impose que toute la ligne corresponde ; `Regex::captures` cherche n'importe où.

<details><summary>Indices</summary>

- `pyo3::import_exception!` importe une exception définie en Python.
- `std::sync::LazyLock` initialise une valeur statique une seule fois.
- `\A` et `\z` ancrent le début et la fin.
- Écris une fonction `parse` sans PyO3 : les exercices 05 et 06 la réutiliseront.

</details>

```sh
uv run pytest tests/test_03_parse_line.py
uv run pytest benchmarks -k "parse_line and not parse_lines"
```

<a id="04"></a>
## 04 - `aggregate_by`

**Python :** `src/loglens/_python/aggregate.py` · **Objectif :** x1.5

Le gain est modeste, et c'est le but de l'exercice : voir ce que coûte la frontière Python/Rust.

```rust
#[pyfunction]
pub fn aggregate_by(
    rows: Vec<(String, f64, bool)>,
) -> HashMap<String, (u64, u64, f64, f64)>
```

**À apprendre**

- Conversion automatique entre `HashMap` et `dict`
- [Conseils de performance de PyO3](https://pyo3.rs/latest/performance.html)

**Pièges**

- Le calcul est trivial : presque tout le temps part dans la conversion de 100 000 tuples.
- Avec `String`, chaque clé est copiée, même s'il n'y a que 50 clés différentes.

<details><summary>Indices</summary>

- `HashMap::entry(...).or_default()` évite une double recherche.
- Commence avec `String`, mesure, puis essaie `pyo3::pybacked::PyBackedStr`, qui lit le texte sans le copier.

</details>

```sh
uv run pytest tests/test_04_aggregate.py
uv run pytest benchmarks -k "aggregate_by"
```

<a id="05"></a>
## 05 - `LogEntry` et `parse_lines`

**Python :** `src/loglens/_python/parser.py` · **Objectif :** x2.5

Un seul appel traite tout le lot, au lieu d'un aller-retour Python/Rust par ligne.

```rust
#[pyclass]
pub struct LogEntry { /* mêmes champs que la dataclass */ }

#[pyfunction]
pub fn parse_lines(lines: Vec<String>) -> (Vec<LogEntry>, usize)
```

**À apprendre**

- [Classes Python en Rust](https://pyo3.rs/latest/class.html) : `#[new]`, `#[getter]`, options de `#[pyclass]`

**Pièges**

- `LogEntry` et `parse_lines` se migrent ensemble : la seconde renvoie la première.
- L'objet doit être immuable et se comparer par valeur, comme la dataclass `frozen`.
- Lever puis attraper une exception Python pour chaque ligne invalide est inutile ici.

<details><summary>Indices</summary>

- Regarde les options `frozen`, `eq` et `get_all` de `#[pyclass]`.
- `is_error` est une propriété calculée : un `#[getter]` suffit.
- Réutilise la fonction `parse` de l'exercice 03, et `impl From<...> for LogEntry`.

</details>

```sh
uv run pytest tests/test_05_parse_lines.py
uv run pytest benchmarks -k "parse_lines"
```

<a id="06"></a>
## 06 - `LogReader`

**Python :** `src/loglens/_python/reader.py` · **Objectif :** x2.5

```rust
#[pymethods]
impl LogReader {
    #[new]
    fn new(path: PathBuf) -> PyResult<Self>;
    fn __iter__(slf: PyRef<'_, Self>) -> PyRef<'_, Self>;
    fn __next__(&mut self) -> PyResult<Option<LogEntry>>;
}
```

**À apprendre**

- [Protocoles et itérateurs](https://pyo3.rs/latest/class/protocols.html)
- La conversion de `io::Error` en exception Python avec `?`

**Pièges**

- `BufRead::lines()` échoue sur de l'UTF-8 invalide, alors que Python le remplace.
- Une fois terminé, l'itérateur doit le rester.
- Les fins de ligne `\r\n` sont acceptées, et `rejected` doit être lisible depuis Python.

<details><summary>Indices</summary>

- Renvoyer `None` depuis `__next__` lève `StopIteration`.
- `read_until` avec un tampon réutilisé évite une allocation par ligne.
- `String::from_utf8_lossy` remplace les octets invalides.

</details>

```sh
uv run pytest tests/test_06_reader.py
uv run pytest benchmarks -k "log_reader"
```

<a id="07"></a>
## 07 - `cluster_messages`

**Python :** `src/loglens/_python/cluster.py` · **Objectif :** x30

```rust
#[pyfunction]
pub fn cluster_messages(
    py: Python<'_>,
    messages: Vec<String>,
    threshold: f64,
) -> Vec<Vec<usize>>
```

**À apprendre**

- [Parallélisme et GIL](https://pyo3.rs/latest/parallelism.html) : `Python::detach`, nommé `allow_threads` dans les anciennes versions

**Pièges**

- Sans `detach`, aucun autre thread Python n'avance pendant le calcul.
- Dans `detach`, tu ne peux plus toucher à un objet Python : le compilateur le refuse.
- Reconvertir les messages en `Vec<char>` à chaque comparaison coûte cher.

<details><summary>Indices</summary>

- Décode tous les messages une fois, avant la boucle.
- `iter_mut().find(...)` cherche le premier groupe qui convient.
- Pour voir l'effet du GIL, lance la fonction dans 1 puis 4 threads Python et compare les durées.

</details>

```sh
uv run pytest tests/test_07_cluster.py
uv run pytest benchmarks -k "cluster_messages"
```

<a id="08"></a>
## 08 - `similarity_matrix`

**Python :** `src/loglens/_python/similarity.py` · **Objectif :** x100

```rust
#[pyfunction]
pub fn similarity_matrix(py: Python<'_>, messages: Vec<String>) -> Vec<Vec<f64>>
```

**À apprendre**

- [rayon](https://docs.rs/rayon/latest/rayon/) : `par_iter`, `map`, `collect`

**Pièges**

- Plusieurs threads ne peuvent pas écrire librement dans la même matrice.
- Libère aussi le GIL, comme en 07.
- Mesure d'abord la version sans rayon : tu sauras ce qui vient de Rust et ce qui vient du parallélisme.

<details><summary>Indices</summary>

- Calcule en parallèle la moitié supérieure, ligne par ligne, puis recopie par symétrie.
- Les lignes sont de longueurs inégales ; rayon répartit le travail pour toi.

</details>

```sh
uv run pytest tests/test_08_similarity_matrix.py
uv run pytest benchmarks -k "similarity_matrix"
```

<a id="a-ne-pas-migrer"></a>
## À ne pas migrer

`normalize_level` (`src/loglens/levels.py`) est appelée pour chaque ligne, ce qui en fait une
candidate tentante. Essaie : sur un Mac Apple Silicon, la version Rust prend environ 70 à 85 ns par
appel, contre 60 ns en Python. Le calcul est si court que le passage de la frontière coûte plus cher.

Migre plutôt du code qui fait **beaucoup de travail par appel**. Laisse en Python ce qui attend le
réseau ou le disque, et ce que le flame graph montre comme négligeable.

## Quand tu es bloqué

La branche `solutions` contient un commit par exercice. Pour en voir un seul :

```sh
git log --oneline origin/solutions
git show <commit>
```

À la fin, vérifie que les deux backends donnent le même rapport :

```sh
LOGLENS_BACKEND=python uv run loglens analyze data/access.log --json > /tmp/python.json
LOGLENS_BACKEND=rust uv run loglens analyze data/access.log --json > /tmp/rust.json
diff /tmp/python.json /tmp/rust.json && echo identiques
```

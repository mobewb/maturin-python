# Rapport : avant et après maturin

**L'analyse de 50 000 lignes de logs passe de 694 ms à 100 ms, soit environ 7 fois plus rapide,
avec un rapport identique.**

- **Avant** : branche `dev`, tout en Python.
- **Après** : branche `solutions`, huit parties réécrites en Rust avec PyO3 et compilées par maturin.
- L'essentiel du gain vient d'une seule fonction, `cluster_messages`.

## Commande complète

Médiane de 9 exécutions de `loglens analyze data/access.log`, démarrage de Python compris.

| | Python | Rust | Gain |
|---|---:|---:|---:|
| Temps total | 694 ms | 100 ms | **x6,9** |

Où passe le temps, sans le démarrage de Python (médiane de 3 exécutions) :

| Étape | Python | Rust | Temps gagné |
|---|---:|---:|---:|
| `cluster_messages` | 477,7 ms | 7,5 ms | 470,2 ms |
| `LogReader` | 187,2 ms | 53,5 ms | 133,7 ms |
| `similarity_matrix` | 5,0 ms | 0,3 ms | 4,7 ms |
| `percentiles` | 4,4 ms | 0,8 ms | 3,6 ms |
| `aggregate_by` | 3,6 ms | 1,5 ms | 2,1 ms |
| Reste en Python | 8,1 ms | 10,2 ms | -2,1 ms |

- `cluster_messages` représente environ 70 % du temps avant, et 10 % après.
- `similarity_matrix` a le plus gros gain isolé, mais compte peu ici : l'analyse ne lui donne que
  10 messages.
- Le code resté en Python est un peu plus lent avec le backend Rust.
- La prochaine cible serait `LogReader`, qui occupe maintenant plus de 70 % du temps.

`levenshtein`, `parse_line` et `parse_lines` n'apparaissent pas : l'analyse d'un fichier n'appelle
pas directement ces versions Rust. Leur logique est réutilisée à l'intérieur de `cluster_messages` et
de `LogReader`.

## Chaque exercice isolé

Médianes de `mise run compare`.

| # | Fonction | Données | Python | Rust | Gain |
|---|---|---|---:|---:|---:|
| [01](#01) | `percentiles` | 200 000 durées | 17,1 ms | 2,8 ms | x6,2 |
| [02](#02) | `levenshtein` | une paire de messages | 92,4 µs | 1,6 µs | x56,8 |
| [03](#03) | `parse_line` | une ligne | 3,0 µs | 0,9 µs | x3,4 |
| [04](#04) | `aggregate_by` | 100 000 lignes, 50 clés | 5,8 ms | 2,2 ms | x2,7 |
| [05](#05) | `LogEntry` et `parse_lines` | 10 000 lignes | 32,5 ms | 9,4 ms | x3,5 |
| [06](#06) | `LogReader` | fichier de 10 000 lignes | 34,0 ms | 10,1 ms | x3,4 |
| [07](#07) | `cluster_messages` | 200 messages | 96,8 ms | 1,5 ms | x65,0 |
| [08](#08) | `similarity_matrix` | 60 messages | 207,5 ms | 0,5 ms | x407,6 |

## Ce que coûte la migration

- **373 lignes de Rust** à maintenir, en plus du Python conservé comme référence.
- Une chaîne de compilation Rust, et un module à compiler pour chaque plateforme cible.
- Aucun changement dans `src/loglens/` : `backend.py` choisit la version Rust dès qu'elle existe.

```text
 mise.toml              |   8 ++
 pyproject.toml         |  19 +++-
 rust/Cargo.lock        | 254 +++++++++++++++++++++++++++++++++++++++++++++++++
 rust/Cargo.toml        |  15 +++
 rust/src/aggregate.rs  |  23 +++++
 rust/src/cluster.rs    |  22 +++++
 rust/src/entry.rs      |  82 ++++++++++++++++
 rust/src/lib.rs        |  35 +++++++
 rust/src/parser.rs     |  70 ++++++++++++++
 rust/src/reader.rs     |  53 +++++++++++
 rust/src/similarity.rs |  60 ++++++++++++
 rust/src/stats.rs      |  28 ++++++
 uv.lock                |  23 +++++
 13 files changed, 690 insertions(+), 2 deletions(-)
```

## Diff de la configuration

Diff git réel entre `dev` et `solutions`.

```diff
diff --git a/mise.toml b/mise.toml
index 35a352a..2d46c21 100644
--- a/mise.toml
+++ b/mise.toml
@@ -1,6 +1,7 @@
 [tools]
 python = "3.14"
 uv = "latest"
+rust = { version = "1.96.0", components = "rustfmt,clippy" }
 
 [tasks.install]
 description = "Installe le projet et les dépendances de développement"
@@ -41,3 +42,10 @@ run = [
 [tasks.lint]
 description = "Vérifie le style et le formatage"
 run = ["uv run ruff check .", "uv run ruff format --check ."]
+
+[tasks.lint-rust]
+description = "Vérifie le formatage et les erreurs courantes du code Rust"
+run = [
+    "cargo fmt --manifest-path rust/Cargo.toml --check",
+    "cargo clippy --manifest-path rust/Cargo.toml -- -D warnings",
+]
diff --git a/pyproject.toml b/pyproject.toml
index 6db2c78..6db22e6 100644
--- a/pyproject.toml
+++ b/pyproject.toml
@@ -10,11 +10,26 @@ dependencies = []
 loglens = "loglens.cli:main"
 
 [build-system]
-requires = ["uv_build>=0.11,<0.12"]
-build-backend = "uv_build"
+requires = ["maturin>=1.17,<2"]
+build-backend = "maturin"
+
+[tool.maturin]
+manifest-path = "rust/Cargo.toml"
+module-name = "loglens._native"
+python-source = "src"
+
+# Recompile automatiquement au prochain `uv run` quand le code Rust change.
+[tool.uv]
+cache-keys = [
+    { file = "pyproject.toml" },
+    { file = "rust/Cargo.toml" },
+    { file = "rust/Cargo.lock" },
+    { file = "rust/src/**/*.rs" },
+]
 
 [dependency-groups]
 dev = [
+    "maturin>=1.17,<2",
     "pyinstrument>=5.0",
     "pytest>=8.3",
     "pytest-benchmark>=5.1",
```

## Diff par fonction

En rouge le Python de référence, en vert le Rust qui prend le relais. Ces blocs mettent les deux
versions face à face : dans le dépôt, le Python n'est pas supprimé. Les imports et les fonctions
auxiliaires sont omis. Pour le diff exact, lance `git diff dev solutions`.

<a id="01"></a>
### 01 - `percentiles` : 17,1 ms → 2,8 ms (x6,2)

La liste Python est convertie une fois en `Vec<f64>`. Cette copie nous appartient, donc elle est triée sur place.

Fichier Rust : [`rust/src/stats.rs`](rust/src/stats.rs)

<details><summary>Voir le diff</summary>

```diff
- def percentiles(values: Sequence[float], qs: Sequence[float]) -> list[float]:
-     """Calcule les percentiles `qs` (de 0 à 100) avec interpolation linéaire."""
-     if not values:
-         raise ValueError("values must not be empty")
-     if any(math.isnan(value) for value in values):
-         raise ValueError("values must not contain NaN")
-
-     ordered = sorted(values)
-     result = []
-     for q in qs:
-         if not 0 <= q <= 100:
-             raise ValueError("percentile must be between 0 and 100")
-         position = (len(ordered) - 1) * q / 100
-         lower = math.floor(position)
-         upper = math.ceil(position)
-         low, high = ordered[lower], ordered[upper]
-         result.append(low + (high - low) * (position - lower))
-     return result
+ #[pyfunction]
+ pub fn percentiles(mut values: Vec<f64>, qs: Vec<f64>) -> PyResult<Vec<f64>> {
+     if values.is_empty() {
+         return Err(PyValueError::new_err("values must not be empty"));
+     }
+     if values.iter().any(|value| value.is_nan()) {
+         return Err(PyValueError::new_err("values must not contain NaN"));
+     }
+
+     // `values` est déjà une copie de la liste Python : on peut la trier sur place.
+     values.sort_unstable_by(f64::total_cmp);
+     qs.into_iter()
+         .map(|q| {
+             if !(0.0..=100.0).contains(&q) {
+                 return Err(PyValueError::new_err(
+                     "percentile must be between 0 and 100",
+                 ));
+             }
+             let position = (values.len() - 1) as f64 * q / 100.0;
+             let low = values[position.floor() as usize];
+             let high = values[position.ceil() as usize];
+             Ok(low + (high - low) * position.fract())
+         })
+         .collect()
+ }
```

</details>

<a id="02"></a>
### 02 - `levenshtein` : 92,4 µs → 1,6 µs (x56,8)

Une double boucle sur des entiers est le cas idéal : beaucoup de calcul pour un seul appel. Le Rust garde aussi une seule ligne de la matrice au lieu de deux. `distance` est séparée de PyO3 pour resservir en 07 et 08.

Fichier Rust : [`rust/src/similarity.rs`](rust/src/similarity.rs)

<details><summary>Voir le diff</summary>

```diff
- def levenshtein(a: str, b: str) -> int:
-     """Nombre minimal d'insertions, suppressions et substitutions pour passer de `a` à `b`."""
-     if a == b:
-         return 0
-     if len(a) < len(b):
-         a, b = b, a
-
-     previous = list(range(len(b) + 1))
-     for i, char_a in enumerate(a, start=1):
-         current = [i]
-         for j, char_b in enumerate(b, start=1):
-             if char_a == char_b:
-                 current.append(previous[j - 1])
-             else:
-                 current.append(1 + min(previous[j - 1], previous[j], current[j - 1]))
-         previous = current
-     return previous[-1]
+ pub fn distance(a: &[char], b: &[char]) -> usize {
+     let mut row: Vec<usize> = (0..=b.len()).collect();
+     for (i, char_a) in a.iter().enumerate() {
+         let mut diagonal = i;
+         row[0] = i + 1;
+         for (j, char_b) in b.iter().enumerate() {
+             let substitution = diagonal + usize::from(char_a != char_b);
+             diagonal = row[j + 1];
+             row[j + 1] = substitution.min(diagonal + 1).min(row[j] + 1);
+         }
+     }
+     row[b.len()]
+ }
+
+ #[pyfunction]
+ pub fn levenshtein(a: &str, b: &str) -> usize {
+     let a: Vec<char> = a.chars().collect();
+     let b: Vec<char> = b.chars().collect();
+     distance(&a, &b)
+ }
```

</details>

<a id="03"></a>
### 03 - `parse_line` : 3,0 µs → 0,9 µs (x3,4)

Le moteur d'expressions régulières de Python est déjà écrit en C, d'où un gain limité. L'exception levée reste `loglens.errors.LogParseError`, importée depuis Rust.

Fichier Rust : [`rust/src/parser.rs`](rust/src/parser.rs)

<details><summary>Voir le diff</summary>

```diff
- def parse_line(line: str) -> Fields:
-     """Découpe une ligne, ou lève `LogParseError` si elle est invalide.
-
-     Champs : ip, timestamp Unix, méthode, chemin, statut, taille, durée en ms, niveau, message.
-     """
-     match = LINE_PATTERN.fullmatch(line)
-     if match is None:
-         raise LogParseError("line does not match the log format")
-     ip, raw_time, method, path, status, size, duration, level, message = match.groups()
-     try:
-         timestamp = int(datetime.strptime(raw_time, TIMESTAMP_FORMAT).timestamp())
-     except ValueError as error:
-         raise LogParseError("invalid timestamp") from error
-     return ip, timestamp, method, path, int(status), int(size), float(duration), level, message
+ /// Version sans PyO3, réutilisable depuis Rust. `Err` contient la cause du rejet.
+ pub fn parse(line: &str) -> Result<Fields<'_>, &'static str> {
+     const MISMATCH: &str = "line does not match the log format";
+     let captures = LINE_PATTERN.captures(line).ok_or(MISMATCH)?;
+     let (
+         _,
+         [
+             ip,
+             raw_time,
+             method,
+             path,
+             status,
+             size,
+             duration,
+             level,
+             message,
+         ],
+     ) = captures.extract();
+     let timestamp = DateTime::parse_from_str(raw_time, "%d/%b/%Y:%H:%M:%S %z")
+         .map_err(|_| "invalid timestamp")?
+         .timestamp();
+     Ok((
+         ip,
+         timestamp,
+         method,
+         path,
+         status.parse().map_err(|_| MISMATCH)?,
+         size.parse().map_err(|_| MISMATCH)?,
+         duration.parse().map_err(|_| MISMATCH)?,
+         level,
+         message,
+     ))
+ }
+
+ #[pyfunction]
+ pub fn parse_line(line: &str) -> PyResult<Fields<'_>> {
+     parse(line).map_err(LogParseError::new_err)
+ }
```

</details>

<a id="04"></a>
### 04 - `aggregate_by` : 5,8 ms → 2,2 ms (x2,7)

C'est le gain le plus faible : le calcul est trivial et il faut lire 100 000 tuples Python. `PyBackedStr` évite de copier chaque clé.

Fichier Rust : [`rust/src/aggregate.rs`](rust/src/aggregate.rs)

<details><summary>Voir le diff</summary>

```diff
- def aggregate_by(rows: Sequence[Row]) -> dict[str, Totals]:
-     """Agrège des lignes `(clé, durée, est_une_erreur)`.
-
-     Renvoie par clé `(nombre, erreurs, durée totale, durée maximale)`. L'ordre des clés n'est pas
-     garanti.
-     """
-     groups: dict[str, Totals] = {}
-     for key, duration, is_error in rows:
-         count, errors, total, longest = groups.get(key, (0, 0, 0.0, 0.0))
-         groups[key] = (count + 1, errors + is_error, total + duration, max(longest, duration))
-     return groups
+ // `PyBackedStr` lit le texte de la chaîne Python sans le copier, contrairement à `String`.
+ #[pyfunction]
+ pub fn aggregate_by(rows: Vec<(PyBackedStr, f64, bool)>) -> HashMap<String, Totals> {
+     let mut groups: HashMap<&str, Totals> = HashMap::new();
+     for (key, duration, is_error) in &rows {
+         let totals = groups.entry(key).or_default();
+         totals.0 += 1;
+         totals.1 += u64::from(*is_error);
+         totals.2 += duration;
+         totals.3 = totals.3.max(*duration);
+     }
+     groups
+         .into_iter()
+         .map(|(key, totals)| (key.to_owned(), totals))
+         .collect()
+ }
```

</details>

<a id="05"></a>
### 05 - `LogEntry` et `parse_lines` : 32,5 ms → 9,4 ms (x3,5)

Un seul appel traite tout le lot. Les lignes invalides sont comptées sans créer d'exception Python. Le prix à payer est un code nettement plus long que la dataclass.

Fichier Rust : [`rust/src/entry.rs`](rust/src/entry.rs)

<details><summary>Voir le diff</summary>

```diff
- @dataclass(frozen=True, slots=True)
- class LogEntry:
-     ip: str
-     timestamp: int
-     method: str
-     path: str
-     status: int
-     size: int
-     duration_ms: float
-     level: str
-     message: str
-
-     @property
-     def is_error(self) -> bool:
-         return self.status >= 500
-
- def parse_lines(lines: Iterable[str]) -> tuple[list[LogEntry], int]:
-     """Découpe un lot de lignes et renvoie les entrées valides et le nombre de lignes rejetées."""
-     entries = []
-     rejected = 0
-     for line in lines:
-         try:
-             entries.append(LogEntry(*parse_line(line)))
-         except LogParseError:
-             rejected += 1
-     return entries, rejected
+ #[pyclass(frozen, eq, get_all, module = "loglens._native")]
+ #[derive(PartialEq)]
+ pub struct LogEntry {
+     ip: String,
+     timestamp: i64,
+     method: String,
+     path: String,
+     status: u16,
+     size: u64,
+     duration_ms: f64,
+     level: String,
+     message: String,
+ }
+
+ impl From<Fields<'_>> for LogEntry {
+     fn from(fields: Fields<'_>) -> Self {
+         let (ip, timestamp, method, path, status, size, duration_ms, level, message) = fields;
+         Self {
+             ip: ip.to_owned(),
+             timestamp,
+             method: method.to_owned(),
+             path: path.to_owned(),
+             status,
+             size,
+             duration_ms,
+             level: level.to_owned(),
+             message: message.to_owned(),
+         }
+     }
+ }
+
+ #[pymethods]
+ impl LogEntry {
+     #[new]
+     #[expect(
+         clippy::too_many_arguments,
+         reason = "même constructeur que la dataclass"
+     )]
+     fn new(
+         ip: String,
+         timestamp: i64,
+         method: String,
+         path: String,
+         status: u16,
+         size: u64,
+         duration_ms: f64,
+         level: String,
+         message: String,
+     ) -> Self {
+         Self {
+             ip,
+             timestamp,
+             method,
+             path,
+             status,
+             size,
+             duration_ms,
+             level,
+             message,
+         }
+     }
+
+     #[getter]
+     fn is_error(&self) -> bool {
+         self.status >= 500
+     }
+ }
+
+ #[pyfunction]
+ pub fn parse_lines(lines: Vec<PyBackedStr>) -> (Vec<LogEntry>, usize) {
+     let entries: Vec<LogEntry> = lines
+         .iter()
+         .filter_map(|line| parse(line).ok().map(LogEntry::from))
+         .collect();
+     let rejected = lines.len() - entries.len();
+     (entries, rejected)
+ }
```

</details>

<a id="06"></a>
### 06 - `LogReader` : 34,0 ms → 10,1 ms (x3,4)

La lecture reste progressive, avec un tampon réutilisé d'une ligne à l'autre. `None` renvoyé par `__next__` devient `StopIteration`.

Fichier Rust : [`rust/src/reader.rs`](rust/src/reader.rs)

<details><summary>Voir le diff</summary>

```diff
- class LogReader:
-     """Itère sur les entrées valides d'un fichier sans le charger entièrement en mémoire.
-
-     Les lignes invalides sont ignorées et comptées dans `rejected`.
-     """
-
-     def __init__(self, path: str | os.PathLike[str]) -> None:
-         self.rejected = 0
-         # Fermé par __next__ en fin de fichier.
-         self._file = open(path, encoding="utf-8", errors="replace", newline="\n")
-
-     def __iter__(self) -> Self:
-         return self
-
-     def __next__(self) -> LogEntry:
-         if self._file.closed:
-             raise StopIteration
-         for line in self._file:
-             try:
-                 return LogEntry(*parse_line(line.removesuffix("\n").removesuffix("\r")))
-             except LogParseError:
-                 self.rejected += 1
-         self._file.close()
-         raise StopIteration
+ #[pyclass(module = "loglens._native")]
+ pub struct LogReader {
+     // `None` une fois la fin du fichier atteinte, ce qui le ferme.
+     file: Option<BufReader<File>>,
+     buffer: Vec<u8>,
+     #[pyo3(get)]
+     rejected: usize,
+ }
+
+ #[pymethods]
+ impl LogReader {
+     #[new]
+     fn new(path: PathBuf) -> PyResult<Self> {
+         // `?` convertit io::Error vers l'exception Python adaptée, comme FileNotFoundError.
+         Ok(Self {
+             file: Some(BufReader::new(File::open(path)?)),
+             buffer: Vec::new(),
+             rejected: 0,
+         })
+     }
+
+     fn __iter__(slf: PyRef<'_, Self>) -> PyRef<'_, Self> {
+         slf
+     }
+
+     fn __next__(&mut self) -> PyResult<Option<LogEntry>> {
+         let Some(file) = &mut self.file else {
+             return Ok(None);
+         };
+         loop {
+             self.buffer.clear();
+             if file.read_until(b'\n', &mut self.buffer)? == 0 {
+                 self.file = None;
+                 return Ok(None);
+             }
+             let line = self.buffer.strip_suffix(b"\n").unwrap_or(&self.buffer);
+             let line = line.strip_suffix(b"\r").unwrap_or(line);
+             match parse(&String::from_utf8_lossy(line)) {
+                 Ok(fields) => return Ok(Some(fields.into())),
+                 Err(_) => self.rejected += 1,
+             }
+         }
+     }
+ }
```

</details>

<a id="07"></a>
### 07 - `cluster_messages` : 96,8 ms → 1,5 ms (x65,0)

Toute la boucle passe en Rust, y compris les appels à `similarity`. `py.detach` libère le GIL pendant le calcul.

Fichier Rust : [`rust/src/cluster.rs`](rust/src/cluster.rs)

<details><summary>Voir le diff</summary>

```diff
- def cluster_messages(messages: Sequence[str], threshold: float) -> list[list[int]]:
-     """Regroupe les messages proches et renvoie leurs indices.
-
-     Le premier message d'un groupe le représente. Chaque message rejoint le premier groupe dont le
-     représentant lui ressemble au moins à `threshold`, sinon il crée un nouveau groupe.
-     """
-     clusters: list[list[int]] = []
-     for index, message in enumerate(messages):
-         for cluster in clusters:
-             if similarity(messages[cluster[0]], message) >= threshold:
-                 cluster.append(index)
-                 break
-         else:
-             clusters.append([index])
-     return clusters
+ #[pyfunction]
+ pub fn cluster_messages(py: Python<'_>, messages: Vec<String>, threshold: f64) -> Vec<Vec<usize>> {
+     // Les données sont copiées côté Rust : les autres threads Python peuvent avancer.
+     py.detach(|| {
+         let messages = decode(&messages);
+         let mut clusters: Vec<Vec<usize>> = Vec::new();
+         for (index, message) in messages.iter().enumerate() {
+             let closest = clusters
+                 .iter_mut()
+                 .find(|cluster| similarity(&messages[cluster[0]], message) >= threshold);
+             match closest {
+                 Some(cluster) => cluster.push(index),
+                 None => clusters.push(vec![index]),
+             }
+         }
+         clusters
+     })
+ }
```

</details>

<a id="08"></a>
### 08 - `similarity_matrix` : 207,5 ms → 0,5 ms (x407,6)

Le gain cumule Rust et le parallélisme de rayon sur 15 cœurs. Il sera plus faible sur une machine qui en a moins.

Fichier Rust : [`rust/src/similarity.rs`](rust/src/similarity.rs)

<details><summary>Voir le diff</summary>

```diff
- def similarity_matrix(messages: Sequence[str]) -> list[list[float]]:
-     """Matrice symétrique des ressemblances entre tous les messages."""
-     size = len(messages)
-     matrix = [[1.0] * size for _ in range(size)]
-     for i in range(size):
-         for j in range(i + 1, size):
-             matrix[i][j] = matrix[j][i] = similarity(messages[i], messages[j])
-     return matrix
+ #[pyfunction]
+ pub fn similarity_matrix(py: Python<'_>, messages: Vec<String>) -> Vec<Vec<f64>> {
+     py.detach(|| {
+         let messages = decode(&messages);
+         // Moitié supérieure en parallèle, puis recopie par symétrie.
+         let upper: Vec<Vec<f64>> = messages
+             .par_iter()
+             .enumerate()
+             .map(|(i, a)| messages[i + 1..].iter().map(|b| similarity(a, b)).collect())
+             .collect();
+
+         let mut matrix = vec![vec![1.0; messages.len()]; messages.len()];
+         for (i, row) in upper.into_iter().enumerate() {
+             for (offset, value) in row.into_iter().enumerate() {
+                 let j = i + 1 + offset;
+                 matrix[i][j] = value;
+                 matrix[j][i] = value;
+             }
+         }
+         matrix
+     })
+ }
```

</details>

## Conditions de mesure

- Apple M5 Pro, 15 cœurs, Python 3.14.4, Rust 1.96.0, PyO3 0.30, compilation en mode release.
- Mesures du 31 décembre 2026, sur les données générées avec la graine 42 pour l'analyse complète.
- Les temps changent d'une machine à l'autre ; compare surtout les gains.

Pour les refaire :

```sh
mise run install
mise run generate
mise run compare
time LOGLENS_BACKEND=python uv run loglens analyze data/access.log
time LOGLENS_BACKEND=rust uv run loglens analyze data/access.log
```

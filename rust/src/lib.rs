use pyo3::prelude::*;

mod parser;
mod similarity;
mod stats;

/// Partie Rust de loglens, importée en Python sous le nom `loglens._native`.
#[pymodule]
mod _native {
    use super::*;

    #[pymodule_export]
    use parser::parse_line;
    #[pymodule_export]
    use similarity::levenshtein;
    #[pymodule_export]
    use stats::percentiles;

    #[pyfunction]
    fn ping() -> &'static str {
        "pong"
    }
}

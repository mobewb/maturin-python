use pyo3::prelude::*;

/// Partie Rust de loglens, importée en Python sous le nom `loglens._native`.
#[pymodule]
mod _native {
    use super::*;

    #[pyfunction]
    fn ping() -> &'static str {
        "pong"
    }
}

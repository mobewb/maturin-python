use pyo3::prelude::*;

mod aggregate;
mod cluster;
mod entry;
mod parser;
mod reader;
mod similarity;
mod stats;

/// Partie Rust de loglens, importée en Python sous le nom `loglens._native`.
#[pymodule]
mod _native {
    use super::*;

    #[pymodule_export]
    use aggregate::aggregate_by;
    #[pymodule_export]
    use cluster::cluster_messages;
    #[pymodule_export]
    use entry::{LogEntry, parse_lines};
    #[pymodule_export]
    use parser::parse_line;
    #[pymodule_export]
    use reader::LogReader;
    #[pymodule_export]
    use similarity::{levenshtein, similarity_matrix};
    #[pymodule_export]
    use stats::percentiles;

    #[pyfunction]
    fn ping() -> &'static str {
        "pong"
    }
}

use pyo3::prelude::*;
use pyo3::pybacked::PyBackedStr;

use crate::parser::{Fields, parse};

#[pyclass(frozen, eq, get_all, module = "loglens._native")]
#[derive(PartialEq)]
pub struct LogEntry {
    ip: String,
    timestamp: i64,
    method: String,
    path: String,
    status: u16,
    size: u64,
    duration_ms: f64,
    level: String,
    message: String,
}

impl From<Fields<'_>> for LogEntry {
    fn from(fields: Fields<'_>) -> Self {
        let (ip, timestamp, method, path, status, size, duration_ms, level, message) = fields;
        Self {
            ip: ip.to_owned(),
            timestamp,
            method: method.to_owned(),
            path: path.to_owned(),
            status,
            size,
            duration_ms,
            level: level.to_owned(),
            message: message.to_owned(),
        }
    }
}

#[pymethods]
impl LogEntry {
    #[new]
    #[expect(
        clippy::too_many_arguments,
        reason = "même constructeur que la dataclass"
    )]
    fn new(
        ip: String,
        timestamp: i64,
        method: String,
        path: String,
        status: u16,
        size: u64,
        duration_ms: f64,
        level: String,
        message: String,
    ) -> Self {
        Self {
            ip,
            timestamp,
            method,
            path,
            status,
            size,
            duration_ms,
            level,
            message,
        }
    }

    #[getter]
    fn is_error(&self) -> bool {
        self.status >= 500
    }
}

#[pyfunction]
pub fn parse_lines(lines: Vec<PyBackedStr>) -> (Vec<LogEntry>, usize) {
    let entries: Vec<LogEntry> = lines
        .iter()
        .filter_map(|line| parse(line).ok().map(LogEntry::from))
        .collect();
    let rejected = lines.len() - entries.len();
    (entries, rejected)
}

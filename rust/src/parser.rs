use std::sync::LazyLock;

use chrono::DateTime;
use pyo3::prelude::*;
use regex::Regex;

// Réutilise l'exception définie en Python : `except LogParseError` marche avec les deux backends.
pyo3::import_exception!(loglens.errors, LogParseError);

static LINE_PATTERN: LazyLock<Regex> = LazyLock::new(|| {
    Regex::new(concat!(
        r"\A([0-9.]+) - - ",
        r"\[([0-9]{2}/[A-Z][a-z]{2}/[1-9][0-9]{3}:[0-9]{2}:[0-9]{2}:[0-5][0-9] [+-][0-9]{4})\] ",
        r#""([A-Z]+) ([^ "]+) HTTP/[0-9.]+" "#,
        r"([0-9]{3}) ([0-9]{1,15}) ([0-9]{1,9}\.[0-9]{1,6}) ",
        r#"([A-Za-z]+) "([^\n]*)"\z"#,
    ))
    .expect("the pattern is valid")
});

pub type Fields<'a> = (
    &'a str,
    i64,
    &'a str,
    &'a str,
    u16,
    u64,
    f64,
    &'a str,
    &'a str,
);

/// Version sans PyO3, réutilisable depuis Rust. `Err` contient la cause du rejet.
pub fn parse(line: &str) -> Result<Fields<'_>, &'static str> {
    const MISMATCH: &str = "line does not match the log format";
    let captures = LINE_PATTERN.captures(line).ok_or(MISMATCH)?;
    let (
        _,
        [
            ip,
            raw_time,
            method,
            path,
            status,
            size,
            duration,
            level,
            message,
        ],
    ) = captures.extract();
    let timestamp = DateTime::parse_from_str(raw_time, "%d/%b/%Y:%H:%M:%S %z")
        .map_err(|_| "invalid timestamp")?
        .timestamp();
    Ok((
        ip,
        timestamp,
        method,
        path,
        status.parse().map_err(|_| MISMATCH)?,
        size.parse().map_err(|_| MISMATCH)?,
        duration.parse().map_err(|_| MISMATCH)?,
        level,
        message,
    ))
}

#[pyfunction]
pub fn parse_line(line: &str) -> PyResult<Fields<'_>> {
    parse(line).map_err(LogParseError::new_err)
}

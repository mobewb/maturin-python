use std::fs::File;
use std::io::{BufRead, BufReader};
use std::path::PathBuf;

use pyo3::prelude::*;

use crate::entry::LogEntry;
use crate::parser::parse;

#[pyclass(module = "loglens._native")]
pub struct LogReader {
    // `None` une fois la fin du fichier atteinte, ce qui le ferme.
    file: Option<BufReader<File>>,
    buffer: Vec<u8>,
    #[pyo3(get)]
    rejected: usize,
}

#[pymethods]
impl LogReader {
    #[new]
    fn new(path: PathBuf) -> PyResult<Self> {
        // `?` convertit io::Error vers l'exception Python adaptée, comme FileNotFoundError.
        Ok(Self {
            file: Some(BufReader::new(File::open(path)?)),
            buffer: Vec::new(),
            rejected: 0,
        })
    }

    fn __iter__(slf: PyRef<'_, Self>) -> PyRef<'_, Self> {
        slf
    }

    fn __next__(&mut self) -> PyResult<Option<LogEntry>> {
        let Some(file) = &mut self.file else {
            return Ok(None);
        };
        loop {
            self.buffer.clear();
            if file.read_until(b'\n', &mut self.buffer)? == 0 {
                self.file = None;
                return Ok(None);
            }
            let line = self.buffer.strip_suffix(b"\n").unwrap_or(&self.buffer);
            let line = line.strip_suffix(b"\r").unwrap_or(line);
            match parse(&String::from_utf8_lossy(line)) {
                Ok(fields) => return Ok(Some(fields.into())),
                Err(_) => self.rejected += 1,
            }
        }
    }
}

use std::collections::HashMap;

use pyo3::prelude::*;
use pyo3::pybacked::PyBackedStr;

type Totals = (u64, u64, f64, f64);

// `PyBackedStr` lit le texte de la chaîne Python sans le copier, contrairement à `String`.
#[pyfunction]
pub fn aggregate_by(rows: Vec<(PyBackedStr, f64, bool)>) -> HashMap<String, Totals> {
    let mut groups: HashMap<&str, Totals> = HashMap::new();
    for (key, duration, is_error) in &rows {
        let totals = groups.entry(key).or_default();
        totals.0 += 1;
        totals.1 += u64::from(*is_error);
        totals.2 += duration;
        totals.3 = totals.3.max(*duration);
    }
    groups
        .into_iter()
        .map(|(key, totals)| (key.to_owned(), totals))
        .collect()
}

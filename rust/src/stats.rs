use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;

#[pyfunction]
pub fn percentiles(mut values: Vec<f64>, qs: Vec<f64>) -> PyResult<Vec<f64>> {
    if values.is_empty() {
        return Err(PyValueError::new_err("values must not be empty"));
    }
    if values.iter().any(|value| value.is_nan()) {
        return Err(PyValueError::new_err("values must not contain NaN"));
    }

    // `values` est déjà une copie de la liste Python : on peut la trier sur place.
    values.sort_unstable_by(f64::total_cmp);
    qs.into_iter()
        .map(|q| {
            if !(0.0..=100.0).contains(&q) {
                return Err(PyValueError::new_err(
                    "percentile must be between 0 and 100",
                ));
            }
            let position = (values.len() - 1) as f64 * q / 100.0;
            let low = values[position.floor() as usize];
            let high = values[position.ceil() as usize];
            Ok(low + (high - low) * position.fract())
        })
        .collect()
}

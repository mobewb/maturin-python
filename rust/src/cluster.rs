use pyo3::prelude::*;

use crate::similarity::{decode, similarity};

#[pyfunction]
pub fn cluster_messages(py: Python<'_>, messages: Vec<String>, threshold: f64) -> Vec<Vec<usize>> {
    // Les données sont copiées côté Rust : les autres threads Python peuvent avancer.
    py.detach(|| {
        let messages = decode(&messages);
        let mut clusters: Vec<Vec<usize>> = Vec::new();
        for (index, message) in messages.iter().enumerate() {
            let closest = clusters
                .iter_mut()
                .find(|cluster| similarity(&messages[cluster[0]], message) >= threshold);
            match closest {
                Some(cluster) => cluster.push(index),
                None => clusters.push(vec![index]),
            }
        }
        clusters
    })
}

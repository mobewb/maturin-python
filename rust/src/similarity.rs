use pyo3::prelude::*;

/// Distance entre deux suites de caractères, avec une seule ligne de la matrice en mémoire.
pub fn distance(a: &[char], b: &[char]) -> usize {
    let mut row: Vec<usize> = (0..=b.len()).collect();
    for (i, char_a) in a.iter().enumerate() {
        let mut diagonal = i;
        row[0] = i + 1;
        for (j, char_b) in b.iter().enumerate() {
            let substitution = diagonal + usize::from(char_a != char_b);
            diagonal = row[j + 1];
            row[j + 1] = substitution.min(diagonal + 1).min(row[j] + 1);
        }
    }
    row[b.len()]
}

pub fn similarity(a: &[char], b: &[char]) -> f64 {
    let longest = a.len().max(b.len());
    if longest == 0 {
        return 1.0;
    }
    1.0 - distance(a, b) as f64 / longest as f64
}

/// Décode chaque message une seule fois, au lieu de le refaire à chaque comparaison.
pub fn decode(messages: &[String]) -> Vec<Vec<char>> {
    messages.iter().map(|m| m.chars().collect()).collect()
}

#[pyfunction]
pub fn levenshtein(a: &str, b: &str) -> usize {
    let a: Vec<char> = a.chars().collect();
    let b: Vec<char> = b.chars().collect();
    distance(&a, &b)
}

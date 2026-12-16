use std::collections::HashMap;

fn first_word(s: &str) -> &str {
    match s.find(char::is_whitespace) {
        Some(i) => &s[..i],
        None => s,
    }
}

fn word_count(text: &str) -> HashMap<&str, usize> {
    let mut counts = HashMap::new();
    for word in text.split_whitespace() {
        *counts.entry(word).or_insert(0) += 1;
    }
    counts
}

fn main() {
    let text = "the quick brown fox the lazy dog the quick";

    println!("first word: {}", first_word(text));

    let counts = word_count(text);
    let mut sorted: Vec<_> = counts.into_iter().collect();
    sorted.sort_by_key(|entry| std::cmp::Reverse(entry.1));
    for (word, n) in &sorted {
        println!("{word}: {n}");
    }

    let owned: String = "hi".to_string();
    let borrowed: &str = &owned;
    let back: String = borrowed.to_string();
    println!("conversions: {borrowed} -> {back}");
}

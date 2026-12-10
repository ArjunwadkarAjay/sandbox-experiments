//! Lesson 05 — Collections: Vec, String, and HashMap.
//!
//! Run: cargo run --bin collections

use std::collections::HashMap;

fn main() {
    // ---------- Vec: growable array ----------
    let mut scores = vec![10, 20, 30];
    scores.push(40);
    println!("scores = {scores:?}, len = {}", scores.len());

    // Access by index — indexing panics out of bounds (use .get() to be safe).
    println!("first = {}, safe fifth = {:?}", scores[0], scores.get(4));

    // Iterate by reference so the vec isn't moved.
    let doubled: Vec<i32> = scores.iter().map(|s| s * 2).collect();
    println!("doubled = {doubled:?}");

    // ---------- String: UTF-8 encoded, growable text ----------
    let mut greeting = String::from("Hello");
    greeting.push_str(", Rust");
    greeting.push('!');
    println!("greeting = {greeting}");

    // Concatenation: `+` takes ownership of the right-hand String.
    let owned = greeting + " (owned)";
    println!("owned = {owned}");

    // Slicing a String gives &str; chars() iterates Unicode characters.
    println!("first char = {:?}", owned.chars().next());
    let word = &"crab🦀"[0..5]; // EXPERIMENT: byte 5 splits the crab emoji
    println!("slice = {word}");

    // ---------- HashMap: key → value ----------
    let mut ages: HashMap<String, u32> = HashMap::new();
    ages.insert(String::from("Alice"), 30);
    ages.insert(String::from("Bob"), 25);
    ages.insert(String::from("Alice"), 31); // keys are unique — overwrites

    println!("ages = {ages:?}");
    println!("Bob's age = {:?}", ages.get("Bob")); // Option<&u32>

    // Entry API: insert only if the key is absent.
    ages.entry(String::from("Carol")).or_insert(28);
    println!("after entry API = {ages:?}");

    // Count word occurrences — a classic HashMap pattern.
    let text = "the cat sat on the mat the cat";
    let mut counts: HashMap<&str, u32> = HashMap::new();
    for word in text.split_whitespace() {
        *counts.entry(word).or_insert(0) += 1;
    }
    println!("word counts = {counts:?}");
}

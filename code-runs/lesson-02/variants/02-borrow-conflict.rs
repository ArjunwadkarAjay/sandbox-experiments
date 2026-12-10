//! Lesson 02 — Ownership, borrowing, and slices (Rust's core idea).
//!
//! Run: cargo run --bin ownership

fn main() {
    // MOVE: heap-backed String is not `Copy`, ownership transfers.
    let s1 = String::from("hello");
    let s2 = s1; // s1 moved into s2
    // println!("{s1}"); // ← uncomment: does not compile (value borrowed after move)
    println!("moved: s2 = {s2}");

    // CLONE: explicit deep copy when you want two owners.
    let s3 = s2.clone();
    println!("cloned: s3 = {s3}, s2 still valid = {s2}");

    // COPY types (integers, bools, chars...) are duplicated, never moved.
    let n1 = 5;
    let n2 = n1;
    println!("copy: n1 = {n1}, n2 = {n2}");

    // IMMUTABLE BORROW (`&`): read without taking ownership.
    let len = calculate_length(&s2);
    println!("borrow: &s2 has length {len}, owner still has: {s2}");

    // MUTABLE BORROW (`&mut`): only one at a time, prevents data races.
    let mut greeting = String::from("hi");
    let borrowed = &greeting;       // EXPERIMENT: hold a live immutable borrow
    greeting.push_str("!!");       // ...while trying to mutate
    println!("borrow: borrowed = {borrowed}, greeting = {greeting}");

    // SLICE: a borrow into part of a collection.
    let text = String::from("rust is fun");
    let first_word = &text[0..4];
    println!("slice: first word = {first_word}");
}

/// Borrows the string — does not take ownership, so the caller keeps it.
fn calculate_length(s: &String) -> usize {
    s.len()
} // `s` goes out of scope here, but it never owned the data.

fn push_world(s: &mut String) {
    s.push_str(", world!");
}

//! Lesson 01 — Variables, mutability, shadowing, and scalar types.
//!
//! Run: cargo run --bin variables

fn main() {
    // `let` bindings are immutable by default.
    let score = 10;
    println!("score = {score}");

    // `mut` allows the binding to be reassigned.
    let mut total = score;
    total += 5;
    println!("total = {total}");

    // Shadowing: create a NEW binding with the same name.
    // This is different from mutation — it can even change the type.
    let score = score * 2;
    let score = score.to_string();
    println!("shadowed score (now a String) = {score}");
    let score = 3.5; // EXPERIMENT: shadow again — what type is score now?
    println!("shadowed again (now a number) = {score}");

    // Common scalar types: integers, floats, bool, char.
    let big: i64 = 1_000_000;
    let pi: f64 = 3.14159;
    let active: bool = true;
    let letter: char = '🦀';
    println!("i64={big}, f64={pi}, bool={active}, char={letter}");

    // Integer division truncates; float division is exact.
    let a = 7 / 2;
    let b = 7.0 / 2.0;
    println!("7 / 2 = {a}, 7.0 / 2.0 = {b}");

    // Explicit conversion with `as` — Rust never converts silently.
    let x: i32 = 42;
    let y = x as f64 * 0.5;
    println!("42 as f64 * 0.5 = {y}");

    // Constants are immutable, annotated, and SCREAMING_CASE.
    const MAX_LEVEL: u32 = 100;
    println!("MAX_LEVEL = {MAX_LEVEL}");

    // Functions and expressions: the last expression (no semicolon) is returned.
    println!("double(21) = {}", double(21));
}

fn double(n: i32) -> i32 {
    n * 2 // no semicolon → this is the return value
}

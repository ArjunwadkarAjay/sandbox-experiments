//! Lesson 06 — Error handling: Option, Result, and the `?` operator.
//!
//! Rust has no exceptions: failures are values you must handle.
//!
//! Run: cargo run --bin error_handling

use std::num::ParseIntError;

fn main() {
    // ---------- Option<T>: a value may be present or absent ----------
    let nums = vec![1, 2, 3];
    let found = nums.iter().find(|&&x| x > 2);
    let missing = nums.iter().find(|&&x| x > 9);
    println!("found = {found:?}, missing = {missing:?}");

    // Pattern matching an Option — no nulls, only Some or None.
    match missing {
        Some(v) => println!("got {v}"),
        None => println!("nothing found (handled, no crash)"),
    }

    // Shorthand: unwrap_or gives a fallback value.
    let value = missing.copied().unwrap(); // EXPERIMENT: unwrap a None instead of using unwrap_or
    println!("unwrap_or = {value}");

    // ---------- Result<T, E>: success or a typed error ----------
    let ok: Result<i32, ParseIntError> = "42".parse();
    let bad: Result<i32, ParseIntError> = "forty-two".parse();
    println!("parse ok = {ok:?}, parse bad = {bad:?}");

    // `?` propagates the error up instead of nesting match statements.
    println!("doubled ok = {:?}", double_str("21"));
    println!("doubled bad = {:?}", double_str("oops"));

    // Recovering from an error with match
    match double_str("oops") {
        Ok(n) => println!("unexpected success: {n}"),
        Err(e) => println!("recovered from error: {e}"),
    }
}

/// A function that can fail. The `?` operator returns Err early if parsing fails.
fn double_str(s: &str) -> Result<i32, ParseIntError> {
    let n: i32 = s.parse()?; // early return on Err, otherwise the value
    Ok(n * 2)
}

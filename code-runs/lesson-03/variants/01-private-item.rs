//! Lesson 03 — Modules, visibility, and crates.
//!
//! Shows how `src/lib.rs` (a library crate) is shared with binaries via
//! `use rust_learning_lab::...`. The `math` module is declared with `pub`
//! in lib.rs, so its items are visible here.
//!
//! Run: cargo run --bin modules

// Bring the library's `math` module into scope.
use rust_learning_lab::math;

fn main() {
    // EXPERIMENT: module declared inside a function — but `hidden` is not `pub`.
    mod secret {
        fn hidden() {
            println!("hi");
        }
    }
    secret::hidden();

    println!("add(2, 3) = {}", math::add(2, 3));
    println!("fibonacci(10) = {}", math::fibonacci(10));
    println!("0°C = {}°F", math::celsius_to_fahrenheit(0.0));

    // Private items stay hidden: `math::secret()` would not compile
    // because it is not marked `pub` in the library crate.
    println!("finished — see src/lib.rs for the module definition");
}

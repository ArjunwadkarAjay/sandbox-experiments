//! Shared helpers for the Rust learning lab.
//!
//! This library crate exists so experiments can practice the module system
//! (`mod`, `pub`, `use`) and unit testing with `cargo test`.

/// Simple math helpers used by the `modules` example and the tests.
pub mod math {
    /// Adds two integers.
    pub fn add(a: i64, b: i64) -> i64 {
        a + b
    }

    /// Computes the nth Fibonacci number (0-indexed) iteratively.
    pub fn fibonacci(n: u32) -> u64 {
        let (mut prev, mut curr) = (0u64, 1u64);
        for _ in 0..n {
            (prev, curr) = (curr, prev + curr);
        }
        prev
    }

    /// Converts Celsius to Fahrenheit.
    pub fn celsius_to_fahrenheit(c: f64) -> f64 {
        c * 9.0 / 5.0 + 32.0
    }
}

#[cfg(test)]
mod tests {
    use super::math;

    #[test]
    fn test_add() {
        assert_eq!(math::add(2, 3), 5);
        assert_eq!(math::add(-1, 1), 0);
    }

    #[test]
    fn test_fibonacci() {
        assert_eq!(math::fibonacci(0), 0);
        assert_eq!(math::fibonacci(1), 1);
        assert_eq!(math::fibonacci(10), 55);
    }

    #[test]
    fn test_add_negative() {
        assert_eq!(math::add(-2, -3), -5);
    } // EXPERIMENT: one extra test in the tests mod

    #[test]
    fn test_celsius_to_fahrenheit() {
        assert_eq!(math::celsius_to_fahrenheit(0.0), 32.0);
        assert_eq!(math::celsius_to_fahrenheit(100.0), 212.0);
    }
}

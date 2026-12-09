//! Integration test: exercises the library crate from outside, the way a
//! dependent crate would. Run with `cargo test`.

use rust_learning_lab::math;

#[test]
fn add_is_commutative() {
    assert_eq!(math::add(4, 5), math::add(5, 4));
}

#[test]
fn fibonacci_grows() {
    let values: Vec<u64> = (0..10).map(math::fibonacci).collect();
    assert_eq!(values, vec![0, 1, 1, 2, 3, 5, 8, 13, 21, 34]);
}

//! Lesson 08 — Iterators and functional-style processing.
//!
//! Run: cargo run --bin iterators

fn main() {
    let numbers = vec![5, 12, 8, 1, 9, 3];

    // Iterators are lazy — nothing runs until a consuming adapter like `collect`.
    let evens: Vec<i32> = numbers.iter().filter(|&&n| n % 2 == 0).copied().collect();
    println!("evens = {evens:?}");

    // map transforms each item; collect builds any container from an iterator.
    let squares: Vec<i32> = numbers.iter().map(|n| n * n).collect();
    println!("squares = {squares:?}");

    // fold = reduce everything into one value (here: the sum).
    let sum = numbers.iter().fold(0, |acc, n| acc + n);
    println!("sum = {sum}");

    // enumerate + zip add index / pair up two sequences.
    for (i, n) in numbers.iter().enumerate() {
        print!("#{i}={n} ");
    }
    println!();

    let names = vec!["a", "b", "c"];
    let values = vec![1, 2, 3];
    let pairs: Vec<(&str, &i32)> = names.iter().copied().zip(values.iter()).collect();
    println!("zipped = {pairs:?}");

    // Iterator chains stay readable instead of nested loops.
    let result: Vec<String> = numbers
        .iter()
        .filter(|&&n| n > 3)
        .map(|n| format!("big:{n}"))
        .collect();
    println!("chain = {result:?}");

    // `any`/`all` short-circuit — useful for quick checks.
    println!(
        "has a 9? {}, all positive? {}",
        numbers.iter().any(|&n| n == 9),
        numbers.iter().all(|&n| n > 0)
    );

    // Custom iterators: implement Iterator for your own type.
    let countdown = Countdown { current: 3 };
    println!("countdown: {:?}", countdown.collect::<Vec<_>>());

    // EXPERIMENT: reuse an already-exhausted iterator
    let mut countdown = Countdown { current: 3 };
    println!("first pass: {:?}", countdown.by_ref().collect::<Vec<_>>());
    println!("second pass: {:?}", countdown.collect::<Vec<_>>());
}

/// A custom iterator — `next()` is the only required method.
struct Countdown {
    current: u32,
}

impl Iterator for Countdown {
    type Item = u32;

    fn next(&mut self) -> Option<Self::Item> {
        if self.current == 0 {
            None
        } else {
            self.current -= 1;
            Some(self.current + 1)
        }
    }
}

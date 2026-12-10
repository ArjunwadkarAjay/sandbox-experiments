//! Lesson 07 — Generics and traits.
//!
//! Run: cargo run --bin traits_generics

// A trait: a shared interface other types can implement.
trait Describable {
    fn describe(&self) -> String;

    // Traits can have default method implementations.
    fn label(&self) -> String {
        format!("[{}]", self.describe())
    }
}

#[derive(Debug)]
struct Task {
    title: String,
    done: bool,
}

#[derive(Debug)]
struct Sensor {
    id: u32,
    reading: f64,
}

// `impl Trait for Type` — wiring a concrete type to the interface.
impl Describable for Task {
    fn describe(&self) -> String {
        let state = if self.done { "done" } else { "open" };
        format!("task '{}' ({state})", self.title)
    }
}

impl Describable for Sensor {
    fn describe(&self) -> String {
        format!("sensor #{} = {:.1}", self.id, self.reading)
    }
}

// Generic function: works for ANY type that satisfies the trait bound `T: Describable`.
fn print_description(item: &impl Describable) {
    println!("{}", item.label());
}

// Same thing written with an explicit generic + bound.
fn longest<'a>(a: &'a str, b: &'a str) -> &'a str {
    if a.len() >= b.len() { a } else { b }
}

// Generic over any Ord (comparable) type — one function for numbers, strings, etc.
fn largest<T: std::cmp::Ord>(items: &[T]) -> &T {
    items.iter().max().unwrap()
}

// EXPERIMENT: a type with no Ord/PartialOrd impl, fed to `largest`
#[derive(Debug)]
struct Point {
    x: i32,
    y: i32,
}

fn main() {
    let task = Task {
        title: String::from("learn traits"),
        done: false,
    };
    let sensor = Sensor { id: 7, reading: 21.5 };

    // Different concrete types, same interface (polymorphism).
    print_description(&task);
    print_description(&sensor);

    println!("longest = {}", longest("rust", "programming"));
    println!("largest int = {}", largest(&[3, 1, 4, 1, 5]));
    println!("largest str = {}", largest(&["pear", "apple", "quince"]));
    println!("largest point = {:?}", largest(&[Point { x: 1, y: 2 }, Point { x: 3, y: 4 }])); // EXPERIMENT: Point: Ord?

    // Generic containers: Vec<T> is generic over its element type.
    let numbers = vec![1, 2, 3];
    let words = vec!["a", "b"];
    println!("numbers: {:?}, words: {:?}", numbers, words);
}

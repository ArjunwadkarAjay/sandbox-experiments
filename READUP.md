# READUP — Rust Learning Lab (Lessons 01–09)

One file to read before/after each lesson. Companion to the runnable lessons in `src/bin/` and the experiment logs in [`code-runs/`](code-runs/README.md).

**How to study with this repo:**
1. Read the lesson section here (the *why*).
2. Run it: `cargo run --bin <name>` — read the code in `src/bin/<name>.rs`.
3. Break it on purpose: the experiments and their real outputs are in `code-runs/lesson-0N/run-log.md`.
4. Answer the self-check questions without scrolling.

---

## Lesson 01 — Variables, mutability, shadowing, types · `variables`

**Core idea:** values are immutable by default; you opt into change with `mut`; the compiler knows every type.

```rust
let score = 10;          // frozen
let mut total = score;   // changeable
total += 5;              // ✅
score = 20;              // ❌ E0384 cannot assign twice to immutable variable
```

- **Shadowing** = creating a *new* binding with the same name. Unlike `mut`, it may change the type (`i32 → String → f64`). Old binding is dropped.
- **Scalar types:** `i32/i64/u32` (integers), `f64` (float default), `bool`, `char` (4-byte Unicode, `'x'` with single quotes).
- **No silent conversions:** `7 / 2 == 3` (integers truncate), `7.0 / 2.0 == 3.5`, cast with `x as f64`.
- **`const`** needs a type + SCREAMING_CASE and is compile-time; `let` is runtime and inferred.
- **Functions return the last *expression*** — add a semicolon and you return `()` instead (`E0308: expected i32, found ()`).

**Self-check:** Why does `let mut x = 5; x = "hi";` fail even though `x` is mutable?

<details><answer>Shadowing can change types, mutation can't — `mut` fixes the type of one variable at birth.</details>

---

## Lesson 02 — Ownership, borrowing, slices · `ownership`

**Core idea:** Rust's three rules — (1) every value has one owner, (2) one owner at a time, (3) borrow instead of taking: many `&` **or** one `&mut`, never both.

```rust
let s2 = s1;            // MOVE: s1 dies (String owns heap memory)
let s3 = s2.clone();    // CLONE: explicit deep copy, always written out
let n = 5; let m = n;   // COPY: ints duplicate automatically (no heap, safe)
```

- **Borrow `&x`** = read without owning; **`&mut x`** = exclusive write. Borrow checker enforces exclusivity → data races impossible by construction.
- Borrows end at their **last use** (NLL), not at a line boundary — a borrow inside a call that returns an owned value ends when the call returns.
- **Slices** (`&text[0..4]`) borrow part of a collection.
- **Two failure kinds:** compile error = rules broken (`E0382` use after move, `E0502` mutate while borrowed); runtime panic = rules OK but data wrong (index out of bounds).

**Self-check:** In `E0502`, the error points at the *later* use of the reader. Why does that make sense?

<details><answer>The borrow must stay alive until its last use — Rust marks the whole overlapping range so you can see where reader and writer collide.</details>

---

## Lesson 03 — Modules, visibility, crates · `modules`

**Core idea:** code is organized in modules; `pub` decides who can see what; a crate is the compile unit.

```rust
// src/lib.rs  (library crate)
pub mod math { pub fn add(a: i64, b: i64) -> i64 { a + b } }

// src/bin/modules.rs  (binary crate)
use rust_learning_lab::math;   // bring the other crate's module in scope
math::add(2, 3);
```

- `src/lib.rs` + `src/bin/*.rs` = **one package, many crates**: the lib is shared, each bin is its own executable.
- **Privacy default:** everything is private to its module (and descendants). No `pub` → not reachable from outside, and the compiler tells you (`E0603 private`).
- `use` = alias for a path, not an include — you still pay for the full path otherwise.
- `#[cfg(test)] mod tests` compiles **only** under `cargo test` — tests live next to the code and can use private items.

**Self-check:** Why can a parent module *not* call a private function of its child?

<details><answer>Privacy means "visible inside this module and everything nested below it" — the parent is outside that boundary. (Children *can* see the parent's private items.)</details>

---

## Lesson 04 — Structs, enums, pattern matching · `structs_enums`

**Core idea:** structs group named data; enums are *one-of-several*; `match` destructures safely and exhaustively.

```rust
struct Player { name: String, score: u32 }
impl Player {
    fn new(name: &str) -> Self { ... }        // associated fn (no self)
    fn add_points(&mut self, p: u32) { ... }  // method, may mutate
}

enum Message { Quit, Move { x: i32, y: i32 }, Write(String) }
match msg {
    Message::Quit => ...,
    Message::Move { x, y } => ...,
    Message::Write(text) => ...,
}   // every arm required — add a variant and the compiler finds your match
```

- `&self` = borrow, `&mut self` = mutate, `Self` = the type itself.
- `#[derive(Debug)]` + `{alice:?}` prints struct/enum contents — a compiler-generated trait impl.
- Struct update syntax `..other` fills missing fields; enum variants can hold data (like tagged unions, but checked).
- **`match` must be exhaustive** (`E0004`) and patterns must name existing fields (`E0027`). `if let` = one-arm match for the common case.

**Self-check:** Why does removing one `match` arm fail the build instead of just falling through like a `switch`?

<details><answer>Falling through silently is how bugs hide; Rust makes "I handled every case" a compile-time guarantee, so adding a variant breaks every incomplete match on purpose.</details>

---

## Lesson 05 — Collections: Vec, String, HashMap · `collections`

**Core idea:** growable containers, each with its own rules about ownership and indexing.

```rust
let mut scores = vec![10, 20, 30];
scores.push(40);
scores[0]            // panics out of bounds
scores.get(4)        // Option<&i32> → None, no panic

let mut s = String::from("Hello");
s.push_str(", Rust");         // append
&s[0..5]                      // byte slice → &str
s.chars().next()              // Unicode-safe iteration

ages.entry("Carol".into()).or_insert(28);   // insert-if-absent
```

- **`Vec<T>`:** indexed, `iter()` borrows, `into_iter()` consumes (moves) the vector.
- **`String` vs `&str`:** `String` = owned/growable UTF-8 buffer; `&str` = borrowed view. Concatenation `+` eats the right-hand `String`.
- **`HashMap`:** keys unique (insert overwrites), values are `Option` from `.get()`, entry API avoids nested ifs.
- Indexing panics on bad bounds; slicing on a non-char-boundary panics — memory-safe, but your logic must be right.

**Self-check:** `for n in numbers.iter() { numbers.push(*n); }` fails — which lesson-02 rule reappears?

<details><answer>Rule 3: `iter()` holds an immutable borrow for the whole loop; `push` needs a mutable borrow → `E0502`.</details>

---

## Lesson 06 — Error handling: Option, Result, `?` · `error_handling`

**Core idea:** failures are *values*. No exceptions, no null — you must handle `Option` and `Result` to move on.

```rust
let found: Option<&i32> = list.iter().find(|&&x| x > 2);   // Some(3)
found.copied().unwrap_or(-1)                                // safe fallback

let ok: Result<i32, _> = "42".parse();                      // Ok(42)
let bad: Result<i32, _> = "oops".parse();                   // Err(ParseIntError)

fn double_str(s: &str) -> Result<i32, ParseIntError> {
    let n: i32 = s.parse()?;   // ? = "on Err, return it now; else unwrap Ok"
    Ok(n * 2)
}
```

- **`Option<T>`** = maybe-nothing (`Some`/`None`); **`Result<T, E>`** = maybe-failure (`Ok`/`Err`).
- **`?`** propagates errors upward — replaces nested matches. It *requires* the function's return type to be `Result`/`Option` (`E0308` otherwise).
- `unwrap()` = "I'm sure it's fine" → panics when wrong. `expect("msg")` = same but with a label. Use in prototypes, not production paths.
- `match` on an Option/Result must cover both arms (`E0004`) — the compiler forces you to decide what failure means.

**Self-check:** What's the difference between a panic from `unwrap()` and an `Err` from `parse()`?

<details><answer>A panic unwinds/aborts immediately — your caller can't recover. An `Err` is a returned value the caller must handle, so failure becomes part of the program's flow.</details>

---

## Lesson 07 — Generics & traits · `traits_generics`

**Core idea:** traits are interfaces; generics are functions/types parameterized by type, with trait *bounds* as requirements.

```rust
trait Describable {
    fn describe(&self) -> String;          // required
    fn label(&self) -> String { format!("[{}]", self.describe()) }  // default
}
impl Describable for Task { fn describe(&self) -> String { ... } }

fn print_description(item: &impl Describable) { ... }        // bounds by position
fn largest<T: Ord>(items: &[T]) -> &T { items.iter().max().unwrap() }
```

- **One function, many types** — monomorphized: the compiler generates a concrete version per type (no runtime cost, no vtable unless you use `dyn`).
- **Bounds are checked:** missing trait method → `E0046`; calling a method that isn't on the trait → `E0599`; passing a non-`Ord` type to `largest` → `E0369`.
- **Default methods** let traits grow without breaking implementors.
- Lifetimes (`<'a>` in `longest`) say: the returned reference lives as long as the inputs.

**Self-check:** `largest(&[1.5, 2.5])` compiles but `largest(&[point_a, point_b])` doesn't. What's missing?

<details><answer>`f64: Ord` is already implemented; `Point` would need `#[derive(PartialOrd, Ord)]` (and total ordering makes sense for it).</details>

---

## Lesson 08 — Iterators & closures · `iterators`

**Core idea:** lazy pipelines of adapters — `map`/`filter`/`collect` — plus closures as first-class functions.

```rust
numbers.iter().filter(|&&n| n % 2 == 0).copied().collect()  // evens
numbers.iter().map(|n| n * n).collect()                     // squares
numbers.iter().fold(0, |acc, n| acc + n)                    // sum
names.iter().zip(values)                                    // pair up
```

- **Lazy:** nothing happens until a *consuming* adapter (`collect`, `sum`, `fold`, `for`) pulls.
- `iter()` borrows, `into_iter()` moves, `iter_mut()` mutably borrows.
- Closures `|args| expr` capture their environment; type is inferred (`|&&x|` = pattern-deref through two reference layers).
- **Custom iterators:** implement `Iterator` with one method — `next()` returning `Option<Item>`. The state lives in `self`, so a spent iterator returns `None` forever (stateful, not replayable).
- `any`/`all` short-circuit; `enumerate`/`zip` add index/pairs; iterator chains beat nested loops for readability.

**Self-check:** Why does calling a custom iterator a second time yield `[]`?

<details><answer>`next()` mutates `self.current`; after returning `None` the state stays at 0 — iterators are state machines you drain, not collections you re-walk (use `.by_ref()` to not consume).</details>

---

## Lesson 09 — Threads, channels, shared state · `concurrency`

**Core idea:** Rust gives you fearless concurrency: the *same* borrow checker extends across threads, so data races fail to compile.

```rust
let h = thread::spawn(move || { ... });   // `move` gives the thread ownership
h.join().unwrap();                        // wait — else main may exit first

let (tx, rx) = mpsc::channel();           // many producers → one consumer
tx.send(msg).unwrap();                    // rx.iter() receives
drop(tx);                                 // close channel so the loop ends

let counter = Arc::new(Mutex::new(0));    // Arc = share across threads
let c2 = Arc::clone(&counter);            // Mutex = only one writes at a time
thread::spawn(move || { *c2.lock().unwrap() += 1; });
```

- **`move` closure:** threads 'static — borrowing `greeting` without `move` is `E0373` (closure may outlive the frame).
- **`join()`:** without it, main can finish and kill the process before the thread prints (output may just vanish).
- **Channels (mpsc):** message passing — *share nothing, send ownership*. Drop every `tx` or the `rx` loop blocks forever (hang → use `timeout` when experimenting).
- **`Arc<Mutex<T>>`:** when sharing is easier than messaging — `Arc` = atomic refcount (like `Rc` but thread-safe), `Mutex` = runtime lock that panics on poisoning if a thread died holding it.
- The compiler's rules (`E0502` across threads via `Send`/`Sync`) are why you don't need `volatile` or locks for *every* variable — only for genuinely shared mutable state.

**Self-check:** Why is `Arc<Mutex<T>>` needed instead of just `Mutex<T>` or just `Arc<T>`?

<details><answer>`Mutex` alone isn't shareable (no ownership transfer), `Arc` alone shares *without* exclusion (data race). Arc = who shares, Mutex = who writes, in that order.</details>

---

## Where to go next (pending in project README)

- Lifetimes in depth (`&'a str`, structs holding references)
- Smart pointers: `Box`, `Rc`, `RefCell` (interior mutability, single-threaded vs `Arc/Mutex`)
- `cargo` workflows: features, workspaces, `clippy` + `fmt` in the loop

## Quick command reference

```bash
cargo run --bin <lesson>        # run one lesson
cargo test                      # run all tests
cargo build                     # compile everything
# experiments (never touch the real files):
rustc --edition 2024 code-runs/lesson-0N/variants/<v>.rs -o /tmp/v && /tmp/v
```

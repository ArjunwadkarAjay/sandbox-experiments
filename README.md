# Rust Learning Lab

Learn Rust by reading, running, and tweaking small single-concept programs. Each file under `src/bin/` is a self-contained lesson you can run on its own.

## Purpose

Build a working mental model of Rust's core ideas — ownership, types, error handling, traits, and concurrency — by running tiny programs rather than reading long chapters. Every example is heavily commented and intentionally short.

## Tools

- Rust (stable toolchain via [rustup](https://rustup.rs/)) — `rustc` 1.100+, Cargo (build tool & test runner)
- No third-party crates; everything uses only the standard library so the focus stays on the language

## Setup

```bash
# Install Rust if you don't have it
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y
source "$HOME/.cargo/env"

# From the repository root (this branch)
cargo build
```

## Experiments (lessons)

Run any lesson individually with `cargo run --bin <name>`:

| # | Concept | Command |
| --- | --- | --- |
| 01 | Variables, mutability, shadowing, scalar types | `cargo run --bin variables` |
| 02 | Ownership, borrowing, references, slices | `cargo run --bin ownership` |
| 03 | Modules, visibility, lib crate vs bins | `cargo run --bin modules` |
| 04 | Structs, enums, `impl`, pattern matching | `cargo run --bin structs_enums` |
| 05 | Collections: `Vec`, `String`, `HashMap` | `cargo run --bin collections` |
| 06 | Error handling: `Option`, `Result`, `?` | `cargo run --bin error_handling` |
| 07 | Generics and traits | `cargo run --bin traits_generics` |
| 08 | Iterators and closures | `cargo run --bin iterators` |
| 09 | Threads, channels, `Arc<Mutex<T>>` | `cargo run --bin concurrency` |

Run everything in sequence:

```bash
for b in variables ownership modules structs_enums collections error_handling traits_generics iterators concurrency; do
  echo "=== $b ==="
  cargo run --quiet --bin "$b"
done
```

## Test instructions

```bash
cargo test        # unit tests in src/lib.rs + integration tests in tests/
cargo run --bin modules   # demonstrates the library crate used by the tests
```

## Layout

```
src/lib.rs          # library crate: shared `math` module + unit tests
src/bin/*.rs        # one runnable lesson per concept
tests/math_test.rs  # integration test using the library crate from outside
```

## Status / pending

- [x] Toolchain installed and project builds
- [x] Lessons 01–09 implemented and runnable
- [x] Unit + integration tests passing
- [ ] Pending: add lessons on lifetimes and smart pointers (`Box`, `Rc`, `RefCell`)
- [ ] Pending: add a lesson on `cargo` workflows (features, workspaces)
- [ ] Pending: add `rustfmt`/`clippy` checks to the workflow

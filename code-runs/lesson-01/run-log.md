# Lesson 01 — Run Log: Variables, Mutability & Types

Date: 2026-12-10 · Original file: `src/bin/variables.rs` (copied to `original.rs`, **never modified**)

## How runs work here

- Variants live in `variants/` — each is a copy of `original.rs` with exactly one change.
- Compile + run directly with `rustc` (lessons are standalone programs), so `src/bin/` is untouched:

```bash
rustc --edition 2024 variants/<name>.rs -o outputs/<name>   # compile
./outputs/<name>                                            # run (if it compiles)
```

---

## Run 1 — `01-assign-immutable.rs`

**Change:** after the first `println!`, added `score = 20;` (reassign an immutable binding).

```diff
 let score = 10;
 println!("score = {score}");
+score = 20; // EXPERIMENT: reassign an immutable binding
+println!("score now = {score}");
```

**Command:** `rustc --edition 2024 variants/01-assign-immutable.rs -o outputs/01-assign-immutable`
**Result:** ❌ exit 1 — compile error (as predicted)

```
error[E0384]: cannot assign twice to immutable variable `score`
 7 |     let score = 10;
   |         ----- first assignment to `score`
 9 |     score = 20;
   |     ^^^^^^^^^^ cannot assign twice to immutable variable
   |
help: consider making this binding mutable
 7 |     let mut score = 10;
   |         +++
```

**Takeaway:** Rust catches immutability violations at compile time. The error message even hands you the fix (`let mut`). Note the compiler points at *both* the first assignment and the offending line — it knows the history.

---

## Run 2 — `02-shadow-f64.rs`

**Change:** after the String shadowing, added `let score = 3.5;` (shadow again with a different type).

```diff
 let score = score.to_string();
 println!("shadowed score (now a String) = {score}");
+let score = 3.5; // EXPERIMENT: shadow again — what type is score now?
+println!("shadowed again (now a number) = {score}");
```

**Command:** `rustc --edition 2024 variants/02-shadow-f64.rs -o outputs/02-shadow-f64 && ./outputs/02-shadow-f64`
**Result:** ✅ exit 0

```
shadowed score (now a String) = 20
shadowed again (now a number) = 3.5
```

**Takeaway:** shadowing changed the type `i32 → String → f64` with zero annotations. This is impossible with `mut` (one variable, one fixed type) — shadowing creates a brand-new variable each time, and the old one is dropped.

---

## Run 3 — `03-semicolon-return.rs`

**Change:** in `double()`, changed `n * 2` → `n * 2;` (expression → statement).

```diff
 fn double(n: i32) -> i32 {
-    n * 2 // no semicolon → this is the return value
+    n * 2; // EXPERIMENT: added a semicolon — now this is a statement returning ()
 }
```

**Command:** `rustc --edition 2024 variants/03-semicolon-return.rs -o outputs/03-semicolon-return`
**Result:** ❌ exit 1 — compile error (as predicted)

```
error[E0308]: mismatched types
  --> variants/03-semicolon-return.rs:46:22
   |
46 | fn double(n: i32) -> i32 {
   |    ------            ^^^ expected `i32`, found `()`
   |    implicitly returns `()` as its body has no tail or `return` expression
47 |     n * 2;
   |          - help: remove this semicolon to return this value
```

**Takeaway:** the semicolon makes the line a *statement* whose value is `()` ("unit", like null). The function then falls off the end returning `()`, which isn't an `i32`. Rust's "last expression = return value" rule is enforced by the type system, and the error names `()` explicitly — that symbol will show up a lot.

---

## Run 4 — `04-division.rs`

**Change:** replaced the division block with the `10/3` prediction test.

```diff
-let a = 7 / 2;
-let b = 7.0 / 2.0;
-println!("7 / 2 = {a}, 7.0 / 2.0 = {b}");
+let a = 10 / 3;
+let b = 10.0 / 3.0;
+let c = 10 as f64 / 3.0;
+println!("10 / 3 = {a}, 10.0 / 3.0 = {b}, 10 as f64 / 3.0 = {c}");
```

**Command:** `rustc --edition 2024 variants/04-division.rs -o outputs/04-division && ./outputs/04-division`
**Result:** ✅ exit 0

```
10 / 3 = 3, 10.0 / 3.0 = 3.3333333333333335, 10 as f64 / 3.0 = 3.3333333333333335
```

**Takeaway:** integer division truncates toward zero (`3`, not `3.33`); floats divide exactly; `as f64` converts *before* dividing. Prediction: `10 as f64 / 3.0` groups as `(10 as f64) / 3.0` — cast binds tighter than division.

---

## Summary

| Run | Experiment | Expected | Actual |
| --- | --- | --- | --- |
| 1 | reassign immutable | compile error | ❌ E0384 ✅ as predicted |
| 2 | shadow with new type | works, type changes | ✅ `String` → `f64` |
| 3 | semicolon in function | compile error | ❌ E0308, found `()` ✅ as predicted |
| 4 | `10/3` integer vs float | `3` vs `3.33…` | ✅ confirmed |

**Score: 4/4 predictions correct.**

## Files

- `original.rs` — untouched copy of the lesson
- `variants/*.rs` — one change each (diffs above)
- `outputs/` — compiled binaries + `*.compile.log` (compiler stderr)

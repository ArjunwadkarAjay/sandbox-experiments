# Lesson 06 — Run Log: Error Handling (Option, Result, `?`)

Date: 2026-12-10 · Original file: `src/bin/error_handling.rs` (copied to `original.rs`, **never modified**)

Method per `AGENTS.md` → see [Learning runs](../../AGENTS.md#learning-runs-code-runs).

```bash
rustc --edition 2024 variants/<name>.rs -o outputs/<name>   # compile
./outputs/<name>                                            # run (if it compiles)
```

---

## Run 1 — `01-unwrap-panic.rs`

**Change:** `missing.copied().unwrap_or(-1)` → `missing.copied().unwrap()` (unwrap a `None`).

```diff
-    let value = missing.copied().unwrap_or(-1);
+    let value = missing.copied().unwrap(); // EXPERIMENT: unwrap a None instead of using unwrap_or
```

**Command:** `rustc --edition 2024 variants/01-unwrap-panic.rs -o outputs/01-unwrap-panic && ./outputs/01-unwrap-panic`
**Result:** 🟥 **exit 0 compiles, but PANICS at runtime** (exit code 101)

```
found = Some(3), missing = None
nothing found (handled, no crash)

thread 'main' (219413) panicked at variants/01-unwrap-panic.rs:23:34:
called `Option::unwrap()` on a `None` value
note: run with `RUST_BACKTRACE=1` environment variable to display a backtrace
```

**Takeaway:** the same line right above (`match missing { Some => ..., None => ... }`) handled `None` gracefully — `unwrap()` is the "I'm sure it's Some" assertion, and when you're wrong it panics with exactly that message. The contrast is the lesson: `unwrap_or`/`match`/`?` make absence a *value*; `unwrap` turns it back into an exception Rust doesn't have.

---

## Run 2 — `02-question-mark-wrong-return.rs`

**Change:** kept the `?` in `double_str` but declared its return type as plain `i32` (and dropped the `Ok(...)` tail).

```diff
-fn double_str(s: &str) -> Result<i32, ParseIntError> {
+fn double_str(s: &str) -> i32 {
+    // EXPERIMENT: return type is plain i32, but the body still uses `?`
     let n: i32 = s.parse()?; // early return on Err, otherwise the value
-    Ok(n * 2)
+    n * 2
 }
```

**Command:** `rustc --edition 2024 variants/02-question-mark-wrong-return.rs -o outputs/02-question-mark-wrong-return`
**Result:** ❌ exit 1 — compile error (predicted E0308 on the `?`; actual codes were **E0277** for the `?` plus two **E0308**s at the call sites — all three shown)

```
error[E0308]: mismatched types
  --> variants/02-question-mark-wrong-return.rs:37:9
   |
36 |     match double_str("oops") {
   |           ------------------ this expression has type `i32`
37 |         Ok(n) => println!("unexpected success: {n}"),
   |         ^^^^^ expected `i32`, found `Result<_, _>`
   |
   = note: expected type `i32`
              found enum `Result<_, _>`

error[E0277]: the `?` operator can only be used in a function that returns `Result` or `Option` (or another type that implements `FromResidual`)
  --> variants/02-question-mark-wrong-return.rs:45:27
   |
43 | fn double_str(s: &str) -> i32 {
   | ----------------------------- this function should return `Result` or `Option` to accept `?`
45 |     let n: i32 = s.parse()?; // early return on Err, otherwise the value
   |                           ^ cannot use the `?` operator in a function that returns `i32`

error: aborting due to 3 previous errors
```

(the third error is the same E0308 on the `Err(e) => ...` arm)

**Takeaway:** `?` is not magic — it desugars to "return `Err(e)` early", which only type-checks if the function's return type can *absorb* a residual (`Result`/`Option`/`Try`). The error spells this out: "this function should return `Result` or `Option`". The downstream E0308s show the ripple: callers still pattern-match on `Ok/Err` because that's what the *old* signature promised. Predicted code was E0308; the toolchain reports the `?` violation as E0277 (the "trait bound / FromResidual" family) — recorded as observed.

---

## Run 3 — `03-match-exhaustive.rs`

**Change:** removed the `Err(e)` arm from the recovery `match double_str("oops")`.

```diff
     match double_str("oops") {
+        // EXPERIMENT: `Err(e)` arm removed — is Result matching still exhaustive?
         Ok(n) => println!("unexpected success: {n}"),
-        Err(e) => println!("recovered from error: {e}"),
     }
```

**Command:** `rustc --edition 2024 variants/03-match-exhaustive.rs -o outputs/03-match-exhaustive`
**Result:** ❌ exit 1 — compile error (as predicted)

```
error[E0004]: non-exhaustive patterns: `Err(_)` not covered
  --> variants/03-match-exhaustive.rs:36:11
   |
36 |     match double_str("oops") {
   |           ^^^^^^^^^^^^^^^^^^ pattern `Err(_)` not covered
   |
note: `Result<i32, ParseIntError>` defined here
  --> /rustc/20ddd01716a87c0fcf06ae4752d85a4abc15bcdf/library/core/src/result.rs:558:0
   ...
   = note: the matched value is of type `Result<i32, ParseIntError>`
help: ensure that all possible cases are being handled by adding a match arm with a wildcard pattern or an explicit pattern as shown
   |
38 ~         Ok(n) => println!("unexpected success: {n}"),
39 ~         Err(_) => todo!(),
   |

error: aborting due to 1 previous error
```

**Takeaway:** the exhaustiveness checker treats `Result` exactly like an enum — because it *is* one. Forgetting `Err` is the error-handling equivalent of lesson 04's missing `Message::Quit` arm (same E0004): the type system guarantees you can never "forget" a failure case in a `match`.

---

## Summary

| Run | Experiment | Expected | Actual |
| --- | --- | --- | --- |
| 1 | `unwrap()` a `None` | runtime panic on `None` | 🟥 `called Option::unwrap() on a None value`, exit 101 ✅ as predicted |
| 2 | `?` in a fn returning `i32` | compile error (E0308 / `?` needs Try) | ❌ **E0277** on the `?` + two E0308s at call sites — spirit as predicted, code differs (recorded) |
| 3 | drop the `Err` match arm | compile error E0004 | ❌ E0004 `Err(_)` not covered ✅ as predicted |

**Score: 3/3 in substance; 1 exact-code mismatch (Run 2 reported E0277 rather than E0308 for the `?` itself).**

## Files

- `original.rs` — untouched copy of the lesson
- `variants/*.rs` — one change each (diffs above)
- `outputs/` — compiled binaries + `*.compile.log` (compiler stderr)

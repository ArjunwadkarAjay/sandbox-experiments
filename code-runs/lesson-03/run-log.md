# Lesson 03 — Run Log: Modules, Visibility & Test Harnesses

Date: 2026-12-10 · Original file: `src/bin/modules.rs` (copied to `original.rs`, **never modified**)

Method per `AGENTS.md` → see [Learning runs](../../AGENTS.md#learning-runs-code-runs).

This lesson depends on the library crate `src/lib.rs`, so the lib is compiled once as an rlib and linked into each variant:

```bash
rustc --edition 2024 --crate-type rlib ../../src/lib.rs -o outputs/librust_learning_lab.rlib   # lib, once
rustc --edition 2024 variants/<name>.rs --extern rust_learning_lab=outputs/librust_learning_lab.rlib -o outputs/<name>
rustc --edition 2024 --test variants/<name>.rs -o outputs/<name>                               # test harness variant
```

---

## Run 1 — `01-private-item.rs`

**Change:** inside `main`, declared a function-local module whose `hidden()` is not `pub`, then called it.

```diff
 fn main() {
+    // EXPERIMENT: module declared inside a function — but `hidden` is not `pub`.
+    mod secret {
+        fn hidden() {
+            println!("hi");
+        }
+    }
+    secret::hidden();
+
     println!("add(2, 3) = {}", math::add(2, 3));
```

**Command:** `rustc --edition 2024 variants/01-private-item.rs --extern rust_learning_lab=outputs/librust_learning_lab.rlib -o outputs/01-private-item`
**Result:** ❌ exit 1 — compile error (as predicted)

```
error[E0603]: function `hidden` is private
  --> variants/01-private-item.rs:19:13
   |
19 |     secret::hidden();
   |             ^^^^^^ private function
   |
note: the function `hidden` is defined here
  --> variants/01-private-item.rs:15:9
   |
15 |         fn hidden() {
   |         ^^^^^^^^^^^

error: aborting due to 1 previous error
```

**Takeaway:** declaring a `mod` inside a function is perfectly legal — scoping is the same as anywhere else: items in a module are **private by default**, so `secret::hidden()` is invisible from `main`. Privacy is enforced by path resolution, and the error helpfully points at *both* the call site and the definition. The fix would be `pub fn hidden()`.

---

## Run 2 — `02-no-extern.rs`

**Change:** deleted the `use rust_learning_lab::math;` line, leaving `math::add(...)` & co. untouched.

```diff
-// Bring the library's `math` module into scope.
-use rust_learning_lab::math;
-
+// EXPERIMENT: `use rust_learning_lab::math;` deleted — is `math` in scope now?
+
 fn main() {
```

**Command:** `rustc --edition 2024 variants/02-no-extern.rs --extern rust_learning_lab=outputs/librust_learning_lab.rlib -o outputs/02-no-extern`
**Result:** ❌ exit 1 — compile error (as predicted; three identical errors, first one shown)

```
error[E0433]: cannot find module or crate `math` in this scope
  --> variants/02-no-extern.rs:12:32
   |
12 |     println!("add(2, 3) = {}", math::add(2, 3));
   |                                ^^^^ use of unresolved module or unlinked crate `math`
   |
   = help: you might be missing a crate named `math`
```

(two more E0433 on the `fibonacci` and `celsius_to_fahrenheit` lines; `error: aborting due to 3 previous errors`)

**Takeaway:** `--extern` only makes the crate *available*; `use` is what puts its items in scope by name. Without the `use`, `math` resolves to nothing and every call fails with E0433. This is exactly why edition 2018+ dropped implicit extern preludes — names must be imported explicitly.

---

## Run 3 — `03-test-harness.rs`

**Change:** this variant is a copy of `src/lib.rs` (not `modules.rs`) with one extra test added to the `#[cfg(test)] mod tests`.

```diff
+    #[test]
+    fn test_add_negative() {
+        assert_eq!(math::add(-2, -3), -5);
+    } // EXPERIMENT: one extra test in the tests mod
+
     #[test]
     fn test_celsius_to_fahrenheit() {
```

**Command:** `rustc --edition 2024 --test variants/03-test-harness.rs -o outputs/03-test-harness && ./outputs/03-test-harness`
**Result:** ✅ exit 0 — test binary passes

```
running 4 tests
test tests::test_add ... ok
test tests::test_add_negative ... ok
test tests::test_celsius_to_fahrenheit ... ok
test tests::test_fibonacci ... ok

test result: ok. 4 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
```

**Takeaway:** `rustc --test` is what `cargo test` does under the hood — it builds a test harness binary that discovers every `#[test]` fn and runs them. The `#[cfg(test)]` module only compiles in this mode (the plain rlib build of the same file ignores it entirely), and the new test slotted in as the 4th, proving tests are additive: add one, run all.

---

## Summary

| Run | Experiment | Expected | Actual |
| --- | --- | --- | --- |
| 1 | call private fn in nested mod | compile error (E0603 / "private") | ❌ E0603 `function hidden is private` ✅ as predicted |
| 2 | delete `use rust_learning_lab::math` | compile error (unresolved module `math`) | ❌ E0433 ×3 `cannot find module or crate math` ✅ as predicted |
| 3 | extra `#[test]` in lib.rs copy | passing test run (4 tests) | ✅ `4 passed; 0 failed` ✅ as predicted |

**Score: 3/3 predictions correct.**

## Files

- `original.rs` — untouched copy of the lesson
- `variants/*.rs` — one change each (diffs above); `03-test-harness.rs` is the lib.rs copy
- `outputs/` — `librust_learning_lab.rlib`, test binary + compiled binaries + `*.compile.log` (compiler stderr)

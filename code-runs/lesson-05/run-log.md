# Lesson 05 — Run Log: Collections (Vec, String, HashMap)

Date: 2026-12-10 · Original file: `src/bin/collections.rs` (copied to `original.rs`, **never modified**)

Method per `AGENTS.md` → see [Learning runs](../../AGENTS.md#learning-runs-code-runs).

```bash
rustc --edition 2024 variants/<name>.rs -o outputs/<name>   # compile
./outputs/<name>                                            # run (if it compiles)
```

---

## Run 1 — `01-index-panic.rs`

**Change:** `scores.get(4)` → `scores[4]` (raw index on a 4-element Vec).

```diff
-    println!("first = {}, safe fifth = {:?}", scores[0], scores.get(4));
+    println!("first = {}, fifth = {:?}", scores[0], scores[4]); // EXPERIMENT: raw index 4 on a 4-element vec
```

**Command:** `rustc --edition 2024 variants/01-index-panic.rs -o outputs/01-index-panic && ./outputs/01-index-panic`
**Result:** 🟥 **exit 0 compiles, but PANICS at runtime** (exit code 101)

```
scores = [10, 20, 30, 40], len = 4

thread 'main' (219406) panicked at variants/01-index-panic.rs:14:59:
index out of bounds: the len is 4 but the index is 4
note: run with `RUST_BACKTRACE=1` environment variable to display a backtrace
```

**Takeaway:** `[]` on a `Vec` is bounds-checked *at runtime* and panics — while `.get(4)` returns `Option` and cannot panic. Note nothing was printed for `first = ...`: `println!` evaluates all its arguments before printing, so the panic swallowed the whole line. Pattern from lesson 02 holds: **compile error = broken rules, runtime panic = wrong data.**

---

## Run 2 — `02-mutate-while-iterate.rs`

**Change:** replaced the lazy `map/collect` block with a loop that pushes into `scores` while iterating over it.

```diff
-    let doubled: Vec<i32> = scores.iter().map(|s| s * 2).collect();
-    println!("doubled = {doubled:?}");
+    // EXPERIMENT: push into `scores` while iterating over it
+    for s in &scores {
+        scores.push(*s);
+    }
+    println!("scores = {scores:?}");
```

**Command:** `rustc --edition 2024 variants/02-mutate-while-iterate.rs -o outputs/02-mutate-while-iterate`
**Result:** ❌ exit 1 — compile error (as predicted)

```
error[E0502]: cannot borrow `scores` as mutable because it is also borrowed as immutable
  --> variants/02-mutate-while-iterate.rs:19:9
   |
18 |       for s in &scores {
   |       -        -------
   |       |        |
   |       |        immutable borrow occurs here
   |  _____|        immutable borrow later used here
   | |
19 | |         scores.push(*s);
   | |         ^^^^^^^^^^^^^^^^ mutable borrow occurs here
20 | |     }
   | |_____- this for loop borrows `scores` immutably, preventing mutation within its body
   |
   = help: consider using an index-based loop instead, or collecting modifications into a separate collection

error: aborting due to 1 previous error
```

**Takeaway:** this is the classic iterator-invalidation bug (would be a data race / dangling iterator in C++) — Rust rejects it because the `for` loop's iterator borrow lives for the whole loop body. The help even suggests the fix: collect first, or mutate by index. If you *do* need both, clone the data you iterate over.

---

## Run 3 — `03-char-boundary.rs`

**Change:** slice a string literal containing a 4-byte emoji at byte 5.

```diff
-    let word = &owned[0..5];
+    let word = &"crab🦀"[0..5]; // EXPERIMENT: byte 5 splits the crab emoji
```

**Command:** `rustc --edition 2024 variants/03-char-boundary.rs -o outputs/03-char-boundary && ./outputs/03-char-boundary`
**Result:** 🟥 **exit 0 compiles, but PANICS at runtime** (exit code 101)

```
scores = [10, 20, 30, 40], len = 4
first = 10, safe fifth = None
doubled = [20, 40, 60, 80]
greeting = Hello, Rust!
owned = Hello, Rust! (owned)
first char = Some('H')

thread 'main' (219410) panicked at variants/03-char-boundary.rs:32:25:
end byte index 5 is not a char boundary; it is inside '🦀' (bytes 4..8 of string)
note: run with `RUST_BACKTRACE=1` environment variable to display a backtrace
```

**Takeaway:** `String` is UTF-8 — byte 5 lands *inside* the crab (bytes 4..8), so slicing would split a code point. Rust refuses at runtime rather than produce invalid UTF-8. The panic message even tells you the emoji's byte range. `char_indices()` / `chars()` are the safe ways to walk text; byte slices are only valid on boundaries.

---

## Summary

| Run | Experiment | Expected | Actual |
| --- | --- | --- | --- |
| 1 | raw index out of bounds | runtime panic (index out of bounds) | 🟥 panicked `the len is 4 but the index is 4`, exit 101 ✅ as predicted |
| 2 | push while iterating | compile error E0502 | ❌ E0502 `scores` mutably + immutably borrowed ✅ as predicted |
| 3 | slice mid-emoji | runtime panic (not a char boundary) | 🟥 panicked `byte index 5 is not a char boundary`, exit 101 ✅ as predicted |

**Score: 3/3 predictions correct.**

## Files

- `original.rs` — untouched copy of the lesson
- `variants/*.rs` — one change each (diffs above)
- `outputs/` — compiled binaries + `*.compile.log` (compiler stderr; empty for the two that compiled cleanly)

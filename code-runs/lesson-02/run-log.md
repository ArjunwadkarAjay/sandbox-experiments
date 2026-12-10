# Lesson 02 — Run Log: Ownership, Borrowing & Slices

Date: 2026-12-10 · Original file: `src/bin/ownership.rs` (copied to `original.rs`, **never modified**)

Method per `AGENTS.md` → see [Learning runs](../../AGENTS.md#learning-runs-code-runs).

```bash
rustc --edition 2024 variants/<name>.rs -o outputs/<name>   # compile
./outputs/<name>                                            # run (if it compiles)
```

---

## Run 1 — `01-use-after-move.rs`

**Change:** uncommented `println!("{s1}");` — use `s1` after `let s2 = s1;` moved it.

```diff
 let s1 = String::from("hello");
 let s2 = s1; // s1 moved into s2
-// println!("{s1}"); // ← uncomment: does not compile (value borrowed after move)
+// EXPERIMENT: use s1 after it was moved into s2
+println!("{s1}");
```

**Command:** `rustc --edition 2024 variants/01-use-after-move.rs -o outputs/01-use-after-move`
**Result:** ❌ exit 1 — compile error (as predicted)

```
error[E0382]: borrow of moved value: `s1`
 7 |     let s1 = String::from("hello");
   |         -- move occurs because `s1` has type `String`, which does not implement the `Copy` trait
 8 |     let s2 = s1;
   |              -- value moved here
10 |     println!("{s1}");
   |                ^^ value borrowed here after move
   |
help: consider cloning the value if the performance cost is acceptable
```

**Takeaway:** `String` owns heap memory. When `s2 = s1`, the *ownership* transfers (a move) so that exactly one owner frees the memory later. Using `s1` again would be a double-free waiting to happen — Rust rejects it at compile time. The error even explains *why*: `String` doesn't implement `Copy`.

---

## Run 2 — `02-borrow-conflict.rs`

**Change:** hold a live immutable reference, then mutate before the reference is last used.

```diff
 let mut greeting = String::from("hi");
-push_world(&mut greeting);
-println!("mutable borrow: {greeting}");
+let borrowed = &greeting;       // EXPERIMENT: hold a live immutable borrow
+greeting.push_str("!!");       // ...while trying to mutate
+println!("borrow: borrowed = {borrowed}, greeting = {greeting}");
```

**Command:** `rustc --edition 2024 variants/02-borrow-conflict.rs -o outputs/02-borrow-conflict`
**Result:** ❌ exit 1 — compile error (as predicted)

```
error[E0502]: cannot borrow `greeting` as mutable because it is also borrowed as immutable
27 |     let borrowed = &greeting;
   |                    --------- immutable borrow occurs here
28 |     greeting.push_str("!!");
   |     ^^^^^^^^^^^^^^^^^^^^^^^ mutable borrow occurs here
29 |     println!("borrow: ... {borrowed} ...");
   |                                   -------- immutable borrow later used here
```

**Takeaway:** the borrow checker tracks *where a borrow is last used*. You can have many `&` borrows OR one `&mut`, never both overlapping. The error points at all three moments (create → mutate → last use) so you can see exactly which ranges overlap.

### 🐛 Attempt 2a (kept for the record): the experiment that *didn't* fail

The first version of this variant was:

```rust
let len = calculate_length(&greeting);   // &greeting passed in...
greeting.push_str("!!");                 // ...mutation right after — expected E0502!
```

**Result:** ✅ exit 0, it compiled. Why? `calculate_length` returns an owned `usize`, not a reference — the borrow of `greeting` ends when the call returns (a compiler feature called **NLL**, non-lexical lifetimes). Borrows don't follow line boundaries; they end at their *last use*.

**Takeaway:** the borrow checker is smarter than "one line = one scope". A borrow only conflicts if the borrow is *still alive* at the point of mutation.

---

## Run 3 — `03-clone-fix.rs`

**Change:** `let s2 = s1;` → `let s2 = s1.clone();` (the exact fix the compiler suggested in Run 1).

```diff
 let s1 = String::from("hello");
-let s2 = s1; // s1 moved into s2
+let s2 = s1.clone(); // EXPERIMENT: explicit deep copy — both keep ownership
```

**Command:** `rustc --edition 2024 variants/03-clone-fix.rs -o outputs/03-clone-fix && ./outputs/03-clone-fix`
**Result:** ✅ exit 0

```
moved: s2 = hello
cloned: s3 = hello, s2 still valid = hello
```

**Takeaway:** clones are *explicit* in Rust. There's no invisible copying — `clone()` says "I know this costs an allocation, I want two owners." If you don't write it, it doesn't happen. (Compiler errors from Runs 1–2 are how Rust keeps that promise.)

---

## Run 4 — `04-slice-out-of-bounds.rs`

**Change:** slice past the end: `&text[0..4]` → `&text[0..20]` (string length is 11).

```diff
-let first_word = &text[0..4];
+let first_word = &text[0..20]; // EXPERIMENT: slice past the end of the string
```

**Command:** `rustc --edition 2024 variants/04-slice-out-of-bounds.rs -o outputs/04-slice-out-of-bounds && ./outputs/04-slice-out-of-bounds`
**Result:** 🟥 **exit 0 compiles, but PANICS at runtime**

```
thread 'main' panicked at variants/04-slice-out-of-bounds.rs:32:27:
end byte index 20 is out of bounds for string of length 11
```

**Takeaway:** this is the boundary of the borrow checker — it guarantees *memory safety* (no use-after-free, no data races), but not *logic correctness*. Out-of-bounds indexes are checked at runtime. Pattern to remember:

- **Compile error** = the rules of ownership/borrowing were broken (your program is wrong before it runs)
- **Runtime panic** = the program obeyed the rules but the *data* was wrong (bounds, unwrap-on-None, divide by zero)

---

## Summary

| Run | Experiment | Expected | Actual |
| --- | --- | --- | --- |
| 1 | use value after move | compile error | ❌ E0382 ✅ as predicted |
| 2 | mutate while borrowed | compile error | ❌ E0502 ✅ as predicted (after 2a false start) |
| 2a | borrow ends at call returning `usize` | (assumed error) | ✅ compiled — NLL lesson learned |
| 3 | clone instead of move | compiles, both usable | ✅ confirmed |
| 4 | slice out of bounds | runtime panic | 🟥 panicked at runtime, not compile time ✅ |

**Score: all predictions held, plus one bonus insight (NLL).**

## Files

- `original.rs` — untouched copy of the lesson
- `variants/*.rs` — one change each (diffs above)
- `outputs/` — compiled binaries + `*.compile.log` (compiler stderr)

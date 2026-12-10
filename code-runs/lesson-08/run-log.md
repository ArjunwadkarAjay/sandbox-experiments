# Lesson 08 — Run Log: Iterators

Date: 2026-12-10 · Original file: `src/bin/iterators.rs` (copied to `original.rs`, **never modified**)

Method per `AGENTS.md` → see [Learning runs](../../AGENTS.md#learning-runs-code-runs).

```bash
rustc --edition 2024 variants/<name>.rs -o outputs/<name>   # compile
./outputs/<name>                                            # run (if it compiles)
```

---

## Run 1 — `01-into-iter-moves.rs`

**Change:** after the `squares` collect, called `numbers.into_iter()` (consuming) and then used `numbers` again.

```diff
     let squares: Vec<i32> = numbers.iter().map(|n| n * n).collect();
     println!("squares = {squares:?}");
+
+    // EXPERIMENT: into_iter takes ownership of `numbers`
+    let consumed: Vec<i32> = numbers.into_iter().collect();
+    println!("consumed = {consumed:?}");
+    println!("numbers again = {numbers:?}");
```

**Command:** `rustc --edition 2024 variants/01-into-iter-moves.rs -o outputs/01-into-iter-moves`
**Result:** ❌ exit 1 — compile error (as predicted)

```
error[E0382]: borrow of moved value: `numbers`
  --> variants/01-into-iter-moves.rs:19:32
   |
 6 |     let numbers = vec![5, 12, 8, 1, 9, 3];
   |         ------- move occurs because `numbers` has type `Vec<i32>`, which does not implement the `Copy` trait
...
17 |     let consumed: Vec<i32> = numbers.into_iter().collect();
   |                                      ----------- `numbers` moved due to this method call
18 |     println!("consumed = {consumed:?}");
19 |     println!("numbers again = {numbers:?}");
   |                                ^^^^^^^ value borrowed here after move
   |
note: `std::iter::IntoIterator::into_iter` takes ownership of the receiver `self`, which moves `numbers`
help: you can `clone` the value and consume it, but this might not be your desired behavior
   |
17 |     let consumed: Vec<i32> = numbers.clone().into_iter().collect();
   |                                     ++++++++

error: aborting due to 1 previous error
```

**Takeaway:** the three iterator methods differ in ownership: `into_iter()` **consumes** the collection (it *is* the "I take ownership" marker), `iter()` borrows, `iter_mut()` mutably borrows. The error even cites the std source: `into_iter` takes `self`, not `&self`. Since every later use of `numbers` (fold, enumerate, chain…) would also fail, this is one move poisoning the rest of the function — exactly like lesson 02's use-after-move.

---

## Run 2 — `02-mutate-while-iterating.rs`

**Change:** replaced the lazy `evens` filter/collect block with a loop that pushes into `numbers` while iterating it.

```diff
-    // Iterators are lazy — nothing runs until a consuming adapter like `collect`.
-    let evens: Vec<i32> = numbers.iter().filter(|&&n| n % 2 == 0).copied().collect();
-    println!("evens = {evens:?}");
+    // EXPERIMENT: mutate `numbers` while an iterator over it is alive
+    for n in numbers.iter() {
+        numbers.push(*n);
+    }
```

**Command:** `rustc --edition 2024 variants/02-mutate-while-iterating.rs -o outputs/02-mutate-while-iterating`
**Result:** ❌ exit 1 — compile error (E0502 as predicted, **plus an E0596** because `numbers` was never declared `mut` — both shown)

```
error[E0596]: cannot borrow `numbers` as mutable, as it is not declared as mutable
  --> variants/02-mutate-while-iterating.rs:10:9
   |
10 |         numbers.push(*n);
   |         ^^^^^^^ cannot borrow as mutable
   |
help: consider changing this to be mutable
   |
 6 |     let mut numbers = vec![5, 12, 8, 1, 9, 3];
   |         +++

error[E0502]: cannot borrow `numbers` as mutable because it is also borrowed as immutable
  --> variants/02-mutate-while-iterating.rs:10:9
   |
 9 |       for n in numbers.iter() {
   |       -        --------------
   |       |        |
   |       |        immutable borrow occurs here
   |  _____|        immutable borrow later used here
   | |
10 | |         numbers.push(*n);
   | |         ^^^^^^^^^^^^^^^^ mutable borrow occurs here
11 | |     }
   | |_____- this for loop borrows `numbers` immutably, preventing mutation within its body
   |
   = help: consider using an index-based loop instead, or collecting modifications into a separate collection

error: aborting due to 2 previous errors
```

**Takeaway:** two independent rules fired: the binding must be `mut` to be mutated at all (E0596), *and* the iterator's borrow must end before mutation (E0502). Even with `let mut numbers`, E0502 would still block this — the `for` loop holds `numbers.iter()` alive across the whole body, so pushing would invalidate the very iterator walking the vec (the iterator-invalidation bug again, lesson 05 Run 2). The suggested fix — collect first — is the idiomatic escape.

---

## Run 3 — `03-iterator-is-stateful.rs`

**Change:** at the end of `main`, drove the same `Countdown` iterator twice — first via `by_ref()`, then directly.

```diff
     let countdown = Countdown { current: 3 };
     println!("countdown: {:?}", countdown.collect::<Vec<_>>());
+
+    // EXPERIMENT: reuse an already-exhausted iterator
+    let mut countdown = Countdown { current: 3 };
+    println!("first pass: {:?}", countdown.by_ref().collect::<Vec<_>>());
+    println!("second pass: {:?}", countdown.collect::<Vec<_>>());
 }
```

**Command:** `rustc --edition 2024 variants/03-iterator-is-stateful.rs -o outputs/03-iterator-is-stateful && ./outputs/03-iterator-is-stateful`
**Result:** ✅ exit 0

```
evens = [12, 8]
squares = [25, 144, 64, 1, 81, 9]
sum = 38
#0=5 #1=12 #2=8 #3=1 #4=9 #5=3
zipped = [("a", 1), ("b", 2), ("c", 3)]
chain = ["big:5", "big:12", "big:8", "big:9"]
has a 9? true, all positive? true
countdown: [3, 2, 1]
first pass: [3, 2, 1]
second pass: []
```

**Takeaway:** an iterator is a *stateful object*, not a list — `next()` mutates `self.current`, so after the first pass the countdown is spent and the second pass yields `[]` immediately (no error, just emptiness). `by_ref()` is what let the first `collect` borrow-but-not-consume the iterator, leaving it usable — had we not used `by_ref()`, `collect()` would have moved it. Double-iteration traps (`zip` of two equal-length iterators) come straight from this statefulness.

---

## Summary

| Run | Experiment | Expected | Actual |
| --- | --- | --- | --- |
| 1 | use `numbers` after `into_iter()` | compile error E0382 | ❌ E0382 borrow of moved value `numbers` ✅ as predicted |
| 2 | push while iterating | compile error E0502 | ❌ E0502 **+ E0596** (binding not `mut`) — both recorded ✅ predicted one present |
| 3 | reuse a spent iterator | compiles, second pass `[]` | ✅ `second pass: []` ✅ as predicted |

**Score: 3/3 predictions correct (Run 2 produced an extra, earlier error on top of the predicted one).**

## Files

- `original.rs` — untouched copy of the lesson
- `variants/*.rs` — one change each (diffs above)
- `outputs/` — compiled binaries + `*.compile.log` (compiler stderr)

# Lesson 04 — Run Log: Structs, Enums & Pattern Matching

Date: 2026-12-10 · Original file: `src/bin/structs_enums.rs` (copied to `original.rs`, **never modified**)

Method per `AGENTS.md` → see [Learning runs](../../AGENTS.md#learning-runs-code-runs).

```bash
rustc --edition 2024 variants/<name>.rs -o outputs/<name>   # compile
./outputs/<name>                                            # run (if it compiles)
```

---

## Run 1 — `01-missing-match-arm.rs`

**Change:** deleted the `Message::Quit => ...` arm from `handle`.

```diff
     match msg {
-        Message::Quit => println!("quit requested"),
+        // EXPERIMENT: `Message::Quit => ...` arm deleted
         Message::Move { x, y } => println!("moving to ({x}, {y})"),
         Message::Write(text) => println!("message: {text}"),
     }
```

**Command:** `rustc --edition 2024 variants/01-missing-match-arm.rs -o outputs/01-missing-match-arm`
**Result:** ❌ exit 1 — compile error (as predicted)

```
error[E0004]: non-exhaustive patterns: `Message::Quit` not covered
  --> variants/01-missing-match-arm.rs:42:11
   |
42 |     match msg {
   |           ^^^ pattern `Message::Quit` not covered
   |
note: `Message` defined here
  --> variants/01-missing-match-arm.rs:33:6
   |
33 | enum Message {
   |      ^^^^^^^
34 |     Quit,
   |     ---- not covered
   = note: the matched value is of type `Message`
help: ensure that all possible cases are being handled by adding a match arm with a wildcard pattern or an explicit pattern as shown
   |
45 ~         Message::Write(text) => println!("message: {text}"),
46 ~         Message::Quit => todo!(),
   |

error: aborting due to 1 previous error
```

**Takeaway:** enums are closed sets — the compiler enumerates every variant and refuses to compile until each one is covered. Note it points at the enum definition itself ("not covered" under `Quit`) so you can see exactly which case is missing, and even drafts the missing arm for you.

---

## Run 2 — `02-mut-method-no-mut.rs`

**Change:** dropped `mut` from the `alice` binding, but `add_points(&mut self)` is still called on it.

```diff
-    let mut alice = Player::new("Alice");
+    let alice = Player::new("Alice"); // EXPERIMENT: dropped `mut` but add_points takes &mut self
     alice.add_points(50);
     alice.add_points(25);
```

**Command:** `rustc --edition 2024 variants/02-mut-method-no-mut.rs -o outputs/02-mut-method-no-mut`
**Result:** ❌ exit 1 — compile error (as predicted)

```
error[E0596]: cannot borrow `alice` as mutable, as it is not declared as mutable
  --> variants/02-mut-method-no-mut.rs:51:9
   |
51 |     let alice = Player::new("Alice"); // EXPERIMENT: dropped `mut` but add_points takes &mut self
   |         ^^^^^ not mutable
52 |     alice.add_points(50);
   |     ----- cannot borrow as mutable
53 |     alice.add_points(25);
   |     ----- cannot borrow as mutable
   |
help: consider changing this to be mutable
   |
51 |     let mut alice = Player::new("Alice"); // EXPERIMENT: dropped `mut` but add_points takes &mut self
   |         +++

error: aborting due to 1 previous error
```

**Takeaway:** a method taking `&mut self` is just a *mutable borrow* of the receiver — and you can only mutably borrow a binding declared `mut`. The error marks the binding *and* both call sites, and hands back the exact `let mut` fix. Immutability is the default even for struct receivers.

---

## Run 3 — `03-wrong-pattern-field.rs`

**Change:** in the `Message::Move` arm, renamed the binding `y` → `z` (the enum field is still `y`).

```diff
-        Message::Move { x, y } => println!("moving to ({x}, {y})"),
+        Message::Move { x, z } => println!("moving to ({x}, {z})"), // EXPERIMENT: pattern says `z`, field is `y`
```

**Command:** `rustc --edition 2024 variants/03-wrong-pattern-field.rs -o outputs/03-wrong-pattern-field`
**Result:** ❌ exit 1 — compile error, but **not the predicted code**: predicted E0027 ("pattern does not mention field `y`"), actual is **E0026** (the pattern names a field that doesn't exist)

```
error[E0026]: variant `Message::Move` does not have a field named `z`
  --> variants/03-wrong-pattern-field.rs:44:28
   |
44 |         Message::Move { x, z } => println!("moving to ({x}, {z})"), // EXPERIMENT: pattern says `z`, field is `y`
   |                            ^ variant `Message::Move` does not have this field
   |
help: a field with a similar name exists
   |
44 -         Message::Move { x, z } => println!("moving to ({x}, {z})"), // EXPERIMENT: pattern says `z`, field is `y`
44 +         Message::Move { x, y } => println!("moving to ({x}, {z})"), // EXPERIMENT: pattern says `z`, field is `y`
   |

error: aborting due to 1 previous error
```

### 🐛 Bonus check: the error the spec predicted (E0027)

Renaming to a *nonexistent* field trips E0026 first. To see E0027 you must merely *omit* `y` (compiled in `/tmp/opencode/bonus/04-omit-field.rs`, same lesson source):

```diff
-        Message::Move { x, y } => println!("moving to ({x}, {y})"),
+        Message::Move { x } => println!("moving to ({x})"),
```

```
error[E0027]: pattern does not mention field `y`
  --> 04-omit-field.rs:44:9
   |
44 |         Message::Move { x } => println!("moving to ({x})"),
   |         ^^^^^^^^^^^^^^^^^^^ missing field `y`
   |
help: include the missing field in the pattern
   |
44 |         Message::Move { x, y } => println!("moving to ({x}, {y})"),
   |                          +++
help: if you don't care about this missing field, you can explicitly ignore it
```

**Takeaway:** struct patterns are *checked both ways*: every field you name must exist (E0026), and every field you don't mention must be explicitly ignored or the compiler cries E0027. The compiler reports the more specific error first — naming a bogus field is a "field not found" before it's a "field omitted". The helpful part: it suggests `y` by similarity and shows the `_`-ignore escape hatch.

---

## Summary

| Run | Experiment | Expected | Actual |
| --- | --- | --- | --- |
| 1 | delete a match arm | compile error E0004 | ❌ E0004 `Message::Quit` not covered ✅ as predicted |
| 2 | call `&mut self` method on non-`mut` binding | compile error E0596 | ❌ E0596 cannot borrow `alice` as mutable ✅ as predicted |
| 3 | pattern names field `z`, enum has `y` | compile error E0027 | ❌ **E0026** (field `z` doesn't exist) — differs; E0027 confirmed via bonus run ✅ recorded honestly |

**Score: 2/3 exact, 1/3 correct-in-spirit (both are pattern-field errors; the exact code depends on *how* the field is wrong).**

## Files

- `original.rs` — untouched copy of the lesson
- `variants/*.rs` — one change each (diffs above)
- `outputs/` — compiled binaries + `*.compile.log` (compiler stderr)

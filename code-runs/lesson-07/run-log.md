# Lesson 07 — Run Log: Generics & Traits

Date: 2026-12-10 · Original file: `src/bin/traits_generics.rs` (copied to `original.rs`, **never modified**)

Method per `AGENTS.md` → see [Learning runs](../../AGENTS.md#learning-runs-code-runs).

```bash
rustc --edition 2024 variants/<name>.rs -o outputs/<name>   # compile
./outputs/<name>                                            # run (if it compiles)
```

---

## Run 1 — `01-missing-trait-method.rs`

**Change:** in `impl Describable for Sensor`, deleted the *body* of `describe`, leaving only the signature.

```diff
 impl Describable for Sensor {
-    fn describe(&self) -> String {
-        format!("sensor #{} = {:.1}", self.id, self.reading)
-    }
+    // EXPERIMENT: `describe` body deleted — trait requires it
+    fn describe(&self) -> String;
 }
```

**Command:** `rustc --edition 2024 variants/01-missing-trait-method.rs -o outputs/01-missing-trait-method`
**Result:** ❌ exit 1 — compile error, but **not the predicted code**: predicted E0046 (`missing method describe`), actual is an **uncoded error** about a body-less function in an impl

```
error: associated function in `impl` without body
  --> variants/01-missing-trait-method.rs:37:5
   |
37 |     fn describe(&self) -> String;
   |     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^-
   |                                 |
   |                                 help: provide a definition for the function: `{ <body> }`

error: aborting due to 1 previous error
```

### 🐛 Bonus check: the error the spec predicted (E0046)

A semicolon is valid *trait-declaration* syntax but not impl syntax. To surface E0046 the method must be **omitted entirely** from an otherwise-empty impl (compiled in `/tmp/opencode/bonus/07-empty-impl.rs`):

```diff
 impl Describable for Sensor {
-    fn describe(&self) -> String {
-        format!("sensor #{} = {:.1}", self.id, self.reading)
-    }
 }
```

```
error[E0046]: not all trait items implemented, missing: `describe`
  --> 07-empty-impl.rs:35:1
   |
 7 |     fn describe(&self) -> String;
   |     ----------------------------- `describe` from trait
...
35 | impl Describable for Sensor {
   | ^^^^^^^^^^^^^^^^^^^^^^^^^^^^ missing `describe` in implementation

error: aborting due to 1 previous error
```

**Takeaway:** trait impls are checked against the trait's item list — a required method must have a body *somewhere*. Rust distinguishes three ways to get this wrong: signature-with-no-body inside an impl (E: no body), method omitted from the impl (E0046), and no impl at all (E0277 at the use site, confirmed while experimenting). The trait file (`fn describe(&self) -> String;`) is where a semicolon belongs — declaration vs. definition is syntax-enforced.

---

## Run 2 — `02-unknown-method.rs`

**Change:** replaced the valid trait call with a call to a method that doesn't exist.

```diff
-    print_description(&sensor);
+    sensor.explode(); // EXPERIMENT: no such method on Sensor
```

**Command:** `rustc --edition 2024 variants/02-unknown-method.rs -o outputs/02-unknown-method`
**Result:** ❌ exit 1 — compile error (as predicted)

```
error[E0599]: no method named `explode` found for struct `Sensor` in the current scope
  --> variants/02-unknown-method.rs:65:12
   |
22 | struct Sensor {
   | ------------- method `explode` not found for this struct
...
65 |     sensor.explode(); // EXPERIMENT: no such method on Sensor
   |            ^^^^^^^ method not found in `Sensor`

error: aborting due to 1 previous error
```

**Takeaway:** method resolution happens on the *concrete type* first — `Sensor` has no inherent `explode`, and none of its traits (only `Describable`) provide one. Note the error names the struct, lists where it looked, and (further down, trimmed) suggests similar existing methods — this is the trait-system equivalent of a typo checker.

---

## Run 3 — `03-generic-not-ord.rs`

**Change:** added a `Point` struct deriving only `Debug`, then passed `Point`s to `largest<T: Ord>`.

```diff
+// EXPERIMENT: a type with no Ord/PartialOrd impl, fed to `largest`
+#[derive(Debug)]
+struct Point {
+    x: i32,
+    y: i32,
+}
+
 fn main() {
     ...
     println!("largest str = {}", largest(&["pear", "apple", "quince"]));
+    println!("largest point = {:?}", largest(&[Point { x: 1, y: 2 }, Point { x: 3, y: 4 }])); // EXPERIMENT: Point: Ord?
```

**Command:** `rustc --edition 2024 variants/03-generic-not-ord.rs -o outputs/03-generic-not-ord`
**Result:** ❌ exit 1 — compile error, but **not the predicted code**: predicted E0369 (`Point` doesn't implement `Ord`), actual is **E0277** (trait bound not satisfied — the generic-bound flavour of the same complaint)

```
error[E0277]: the trait bound `Point: Ord` is not satisfied
  --> variants/03-generic-not-ord.rs:77:46
   |
77 |     println!("largest point = {:?}", largest(&[Point { x: 1, y: 2 }, Point { x: 3, y: 4 }])); // EXPERIMENT: Point: Ord?
   |                                      ------- ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ the trait `Ord` is not implemented for `Point`
   |                                      |
   |                                      required by a bound introduced by this call
   |
note: required by a bound in `largest`
  --> variants/03-generic-not-ord.rs:52:15
   |
52 | fn largest<T: std::cmp::Ord>(items: &[T]) -> &T {
   |               ^^^^^^^^^^^^^ required by this bound in `largest`
help: consider annotating `Point` with `#[derive(Ord)]`
   |
58 + #[derive(Ord)]
59 | struct Point {
   |

error: aborting due to 1 previous error
```

**Takeaway:** generic bounds are checked *at the call site*, monomorphized per type: `largest` compiles fine for `i32` and `&str` (both `Ord`), and only explodes when `Point` is substituted. The error traces the full chain — call → bound in `largest` — and hands you the exact `#[derive(Ord)]` fix. (E0369 is the same family when you use `<`/`>` directly; rustc reports bound violations on generic calls as E0277 — recorded as observed.)

---

## Summary

| Run | Experiment | Expected | Actual |
| --- | --- | --- | --- |
| 1 | delete trait method body | compile error E0046 | ❌ uncoded `associated function in impl without body`; **E0046 confirmed** via bonus run (omit the method) ✅ spirit as predicted |
| 2 | call nonexistent method | compile error E0599 | ❌ E0599 `no method named explode` ✅ as predicted |
| 3 | non-`Ord` type into `largest` | compile error E0369 | ❌ **E0277** `Point: Ord` not satisfied — same violation, generic-bound code (recorded) |

**Score: 3/3 rejections as predicted; 2 exact-code mismatches (E0046 needs omission, not a body-less signature; bound violations report E0277).**

## Files

- `original.rs` — untouched copy of the lesson
- `variants/*.rs` — one change each (diffs above)
- `outputs/` — compiled binaries + `*.compile.log` (compiler stderr)

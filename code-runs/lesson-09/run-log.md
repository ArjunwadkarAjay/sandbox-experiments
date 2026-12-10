# Lesson 09 — Run Log: Threads, Channels & Shared State

Date: 2026-12-10 · Original file: `src/bin/concurrency.rs` (copied to `original.rs`, **never modified**)

Method per `AGENTS.md` → see [Learning runs](../../AGENTS.md#learning-runs-code-runs).

⚠️ Every run in this lesson goes through `timeout 3` (Run 3 is designed to hang):

```bash
rustc --edition 2024 variants/<name>.rs -o outputs/<name>   # compile
timeout 3 ./outputs/<name>                                   # run — always bounded
```

---

## Run 1 — `01-no-join.rs`

**Change:** commented out `handle.join().expect("thread panicked");` — main never waits for the spawned thread.

```diff
-    // Join waits for the thread to finish — otherwise main may exit first.
-    handle.join().expect("thread panicked");
+    // EXPERIMENT: no join — does main exit before the thread prints?
+    // handle.join().expect("thread panicked");
```

**Command:** `rustc --edition 2024 variants/01-no-join.rs -o outputs/01-no-join` then `timeout 3 ./outputs/01-no-join` (run 3×)
**Result:** ✅ exit 0 — compiles (one warning) and **the `spawned:` line appeared in all 3 runs** (expected: usually missing — recorded honestly)

Compile log:

```
warning: unused variable: `handle`
  --> variants/01-no-join.rs:13:9
   |
13 |     let handle = thread::spawn(move || {
   |         ^^^^^^ help: if this is intentional, prefix it with an underscore: `_handle`
   |
   = note: `#[warn(unused_variables)]` (part of `#[warn(unused)]`) on by default

warning: 1 warning emitted
```

Run output (identical for runs 1, 2, 3):

```
spawned: hello from a thread
worker said: message from worker 1
worker said: message from worker 2
worker said: message from worker 3
final counter = 5
```

exit=0 each time.

**Takeaway:** predicted "usually misses the spawned line" — it didn't, and the reason is instructive: main doesn't exit early here. After spawning, it still waits in `for received in rx` for three workers that `sleep` 100/200/300 ms, so the detached thread has ~600 ms to print long before `main` returns. The race is real in principle (nothing *synchronizes* on the thread — the `handle` is now dead weight, hence the warning), but this program's structure masks it. Honest lesson: without `join`, output ordering/liveness is *unspecified* — it just happened to work, three times running; on a loaded or faster machine it need not.

---

## Run 2 — `02-closure-needs-move.rs`

**Change:** removed `move` from the first `thread::spawn` closure, so it borrows `greeting` instead of taking ownership.

```diff
-    let handle = thread::spawn(move || {
+    let handle = thread::spawn(|| { // EXPERIMENT: dropped `move` — closure borrows greeting
         println!("spawned: {greeting}");
     });
```

**Command:** `rustc --edition 2024 variants/02-closure-needs-move.rs -o outputs/02-closure-needs-move`
**Result:** ❌ exit 1 — compile error (as predicted)

```
error[E0373]: closure may outlive the current function, but it borrows `greeting`, which is owned by the current function
  --> variants/02-closure-needs-move.rs:13:32
   |
13 |     let handle = thread::spawn(|| { // EXPERIMENT: dropped `move` — closure borrows greeting
   |                                ^^ may outlive borrowed value `greeting`
14 |         println!("spawned: {greeting}");
   |                             -------- `greeting` is borrowed here
   |
note: function requires argument type to outlive `'static`
  --> variants/02-closure-needs-move.rs:13:18
   |
13 |       let handle = thread::spawn(|| { // EXPERIMENT: dropped `move` — closure borrows greeting
   |  __________________^
14 | |         println!("spawned: {greeting}");
15 | |     });
   | |______^
help: to force the closure to take ownership of `greeting` (and any other referenced variables), use the `move` keyword
   |
13 |     let handle = thread::spawn(move || { // EXPERIMENT: dropped `move` — closure borrows greeting
   |                                ++++

error: aborting due to 1 previous error
```

**Takeaway:** `thread::spawn` requires a `'static` closure — the thread may outlive the function that created it, so a borrow of a local `String` can't be allowed (it would dangle). This is the *concurrency* face of lesson 02's ownership rules, and the fix is exactly the `move` keyword the original code used: transfer ownership so the thread owns its data. The error names both problems — "may outlive" and "requires `'static`" — and suggests `move`.

---

## Run 3 — `03-channel-never-drops-sender.rs`

**Change:** commented out `drop(tx);` so the original sender stays alive forever.

```diff
-    drop(tx); // drop the original sender so the channel can close
+    // drop(tx); // EXPERIMENT: sender never dropped — does `rx` ever close?
```

**Command:** `rustc --edition 2024 variants/03-channel-never-drops-sender.rs -o outputs/03-channel-never-drops-sender` then `timeout 3 ./outputs/03-channel-never-drops-sender`
**Result:** 🟥 **exit 0 compiles, but HANGS** — killed by `timeout`, **exit code 124**, partial output:

```
spawned: hello from a thread
worker said: message from worker 1
worker said: message from worker 2
worker said: message from worker 3
```
```
(exit=124 — killed by timeout after 3s; `final counter = 5` never printed)
```

**Takeaway:** `for received in rx` ends only when the channel is *closed*, which happens when **every** sender is dropped. The three cloned producers finished and dropped their `tx`, but the original `tx` still lives in `main` — so after the three messages are delivered, `rx.iter()` blocks forever waiting for a fourth. This is mpsc's design: no message = "maybe more coming" as long as any sender exists. Deadlock-by-forgetting-to-drop is a *logical* hang, not a crash — hence `timeout` (exit 124) rather than a panic. Fix: `drop(tx)` (or let `tx` go out of scope).

---

## Summary

| Run | Experiment | Expected | Actual |
| --- | --- | --- | --- |
| 1 | comment out `join()` | compiles; `spawned:` usually missing (racy) | ✅ compiles (unused-`handle` warning); `spawned:` **appeared in all 3 runs** — main waits ~600 ms anyway; race unproven but real ✅ recorded honestly |
| 2 | drop `move` from spawn closure | compile error E0373 | ❌ E0373 closure may outlive, borrows `greeting` ✅ as predicted |
| 3 | never `drop(tx)` | compiles but hangs | 🟥 exit **124** via `timeout 3`, printed all 3 messages then blocked ✅ as predicted |

**Score: 3/3 in substance; Run 1's "usually missing" prediction did not reproduce in this workload (3/3 runs printed the line).**

## Files

- `original.rs` — untouched copy of the lesson
- `variants/*.rs` — one change each (diffs above)
- `outputs/` — compiled binaries + `*.compile.log` (compiler stderr)

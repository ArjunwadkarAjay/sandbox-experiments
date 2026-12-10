# Code Runs

A running log of every experiment: the command executed, the change made to the file, and the actual output.

📖 **Study first:** the full explanations for all lessons live in [`READUP.md`](../READUP.md).

**Rule:** experiments run on **copies** inside this folder — files under `src/bin/` are never modified. Copies are compiled directly with `rustc` (or `cargo` with `--manifest-path` where needed), so the real lessons stay pristine.

## Structure

```
code-runs/
├── README.md            ← this index
└── lesson-01/
    ├── run-log.md       ← commands + diffs + outputs + takeaways
    ├── original.rs      ← untouched copy of the lesson source
    ├── variants/        ← copies, one change each
    └── outputs/         ← compiled binaries and compiler logs
```

## Index

| Lesson | Topic | Status |
| --- | --- | --- |
| [lesson-01](lesson-01/run-log.md) | Variables, mutability, shadowing, scalar types, division, expressions vs statements | ✅ 4/4 runs, 2 errors reproduced as predicted |
| [lesson-02](lesson-02/run-log.md) | Ownership, moves, clones, borrowing rules, slices, compile error vs panic | ✅ 5 runs (incl. one NLL surprise), E0382 + E0502 reproduced |
| [lesson-03](lesson-03/run-log.md) | Modules, visibility, lib vs bin crates, `#[cfg(test)]` harness | ✅ 3 runs, E0603 + E0433 + test run `4 passed` |
| [lesson-04](lesson-04/run-log.md) | Structs, enums, `impl`, exhaustive `match` | ✅ 3 runs, E0004 + E0596 + E0026 (E0027 reproduced as bonus) |
| [lesson-05](lesson-05/run-log.md) | Vec/String/HashMap, index panic, mutate-while-iterate, char boundaries | ✅ 3 runs, E0502 + 2 runtime panics |
| [lesson-06](lesson-06/run-log.md) | Option, Result, `?`, unwrap vs recover | ✅ 3 runs, unwrap panic + E0277/E0308 + E0004 |
| [lesson-07](lesson-07/run-log.md) | Traits, generics, trait bounds, method resolution | ✅ 3 runs, E0599 + bound violations (E0046 reproduced as bonus) |
| [lesson-08](lesson-08/run-log.md) | Iterators: `into_iter` moves, lazy/stateful custom iterators | ✅ 3 runs, E0382 + E0502 + spent iterator `[]` |
| [lesson-09](lesson-09/run-log.md) | Threads, `join`, `move` closures, channels, hang diagnosis | ✅ 3 runs, E0373 + timeout-124 hang + masked-race finding |

**Totals:** 9 lessons · 29 runs · every prediction recorded as-is, surprises included (see the ⚠️ rows in each log).

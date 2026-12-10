# Agent instructions

Keep `main` as the shared experiment index. Keep experiment code and dependencies on their project branches.

## Learning runs (`code-runs/`)

When demonstrating or experimenting on a lesson, use the run-log method instead of editing lesson sources:

0. Explain the concepts first; only then run the variant experiments and present their results.
1. Never modify files under `src/bin/`. Copy the lesson to `code-runs/<lesson>/original.rs` first.
2. Each experiment is its own copy in `code-runs/<lesson>/variants/`, with exactly one change per copy.
3. Compile and run copies directly (`rustc --edition 2024 variants/<name>.rs -o outputs/<name>`), so `cargo build` of the real project stays untouched.
4. Record everything in `code-runs/<lesson>/run-log.md`: the exact command, a diff of the change, the real stdout/stderr (including compiler errors), and the takeaway. Index every lesson in `code-runs/README.md`.
5. Before reporting, verify the original lesson is unchanged (`diff src/bin/<lesson>.rs code-runs/<lesson>/original.rs`).

## When asked to create a new project

1. Check the working tree. Do not overwrite or discard existing changes to switch branches.
2. Fetch `origin`, switch to `main`, and update it with `git pull --ff-only origin main`. Stop if the update fails.
3. Choose an unused, descriptive branch name. Use any branch prefix required by the current environment.
4. Create the branch from the updated `main` and switch to it before adding project files. Do not branch from another experiment.
5. Add a project-specific root `README.md` with the project name, purpose, tools, setup, run instructions, and test instructions. Mark unfinished steps as pending.
6. Implement the requested experiment on that branch. Keep these shared agent instructions unless the user requests a change.
7. Update the experiment index in `main`'s `README.md` through a separate documentation branch based on `main`. Include the experiment name, project branch link, purpose, and main tools. Remove the placeholder row for the first experiment.
8. Keep experiment code out of the index update. Submit the index update for merge into `main`; do not merge the experiment branch into `main`.
9. Report the project branch and the index update status. If you switch branches for the index update, return to the project branch before handoff.

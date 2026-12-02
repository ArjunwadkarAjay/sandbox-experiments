# Agent instructions

Keep `main` as the shared experiment index. Keep experiment code and dependencies on their project branches.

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

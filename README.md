# repo-standards

What the repositories of [nofuturekid](https://github.com/nofuturekid) and [hellwand](https://github.com/hellwand) have in common.

## Rules

- `main`, for everyone: no deletion, no force push, linear history, signed commits, the check `required` is green on the newest state.
- `main`, admins may push past it: changes arrive through a pull request. No approval needed.
- Tags `v*` can be neither moved nor deleted.
- Merges by rebase; squash only where an auto-port lands its own pull requests. Merged branches are deleted.
- Secret scanning with push protection, vulnerability alerts, private vulnerability reporting, actions only by commit SHA.

GitHub cannot sign the commits of a rebase merge, so its rebase button is refused on `main`. Land a green, up-to-date
pull request with `git push origin <branch>:main`; GitHub then marks it as merged.

`repos.json` lists the public repositories and their exceptions.

```
./standards.py check                 # show differences, change nothing
./standards.py apply owner/repo ...  # bring these repositories in line
```

## Workflows

- One job named `required` that a pull request must pass. With several jobs it only collects their results.
- Every action by commit SHA with the version as a comment, `ubuntu-26.04`, a time limit per job, the smallest permissions,
  and a new push cancels the old run of a pull request.
- A pull request that changes only documentation still reports `required`; never use `paths-ignore` on that workflow.
- Reviews on request: [claude-workflows](https://github.com/nofuturekid/claude-workflows).

What a repository builds and tests stays its own business.

## Renovate

`default.json` is the shared preset: Monday mornings, grouped, never merged automatically. In a repository:

```json
{ "extends": ["github>nofuturekid/repo-standards"] }
```

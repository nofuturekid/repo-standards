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
  and a new push cancels the old run of a pull request. Runs on `main` are never grouped:
  GitHub keeps only one waiting run per group and drops the others, so a commit would stay untested.
- A pull request that changes only documentation still reports `required`; never use `paths-ignore` on that workflow.
- `claude-review.yml` refers to `main` of claude-workflows, not to a commit: the sign-in accepts only that. Renovate leaves it alone.
- Reviews on request: [claude-workflows](https://github.com/nofuturekid/claude-workflows).

What a repository builds and tests stays its own business.

## Renovate

`default.json` is the shared preset: Monday mornings, grouped, never merged automatically. Every repository has a
`renovate.json`, otherwise Renovate opens a pull request to ask for one:

```json
{ "extends": ["github>nofuturekid/repo-standards"] }
```

Automatic updates need the Renovate app for the account that owns the repository. After installing it for all
repositories, set the account to *Renovate Only* and *Scan and Alert* on <https://developer.mend.io>: the default
*Scan Only* is silent and opens no pull requests.

## Decisions

Why it is this way, so that nobody has to work it out again. The exceptions of single repositories are in `repos.json`.

- **`main` plus pull requests, no `develop`.** Users get releases, packages or images, so an unreleased `main` disturbs nobody.
  The exception is obsbot4linux-dux: `dms plugins update` installs straight from `main`, so `main` holds only released versions
  there and work happens on `develop`.
- **Nobody bypasses signatures, history and checks,** not even the owner. Only the pull request rule has an exception for admins,
  because landing is a push.
- **Rebase, not squash.** Commits keep their hashes and signatures. The auto-ports have to squash: the workflow token can land
  only through a pull request, and GitHub signs a squash commit but not a rebased one.
- **Build and test steps are not shared.** Rust, Go, Android, Python and Arch packages have too little in common; only the frame is.
- **An existing check name may stay** where docs and tools depend on it (nova: `build`).
- **Renovate instead of Dependabot,** because it also updates versions in scripts and container digests.

## History

- **2026-12-28:** the standard was written down from the rules of the hellwand repositories and applied to all active own
  repositories. New everywhere: `/claude review`. ha-aareon-crm left GitHub's classic branch protection, media-inbox left
  Dependabot, and the auto-ports of ha-bambulab-signed and openlogi-pkg land through a pull request instead of moving `main`.

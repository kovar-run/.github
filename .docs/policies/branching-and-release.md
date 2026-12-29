# Branching and release policy

## The two long-lived branches

| Branch | Role | Who writes to it |
|---|---|---|
| **`dev`** (default) | integration branch for ongoing work; every pull request targets it | squash merges of pull requests with a green `check`; for a branch that joins others, `--join` below |
| **`main`** | only work that is **fully done**: consistent, reviewed, and meeting its exit criteria | release pull requests from `dev`, and hotfixes |

`main` is never pushed to directly. Long-lived feature lines approved in a decision (for example the website's `site-kovar`, BR-16) are protected like `main` and merge to `main` only through their own merge bar. Both branches are protected where the plan allows it: pull request required, at least one approving review, status checks green, linear history, no force pushes.

## Feature branches

- Branch from `dev`: `<type>/<short-topic>`, for example `spec/loan-two-phase`, `book/ch09-edge-cases`, `fix/tla-connpool-cfg`, `chore/ci-cache`. Types: `feat`, `fix`, `spec`, `book`, `docs`, `model`, `test`, `chore`, `release`, `hotfix`.
- Keep a branch to one task (one `.tasks/` item). Rebase on `dev` before review; do not merge `dev` into it.
- Merge with **squash**, through `python3 .dev/flow/merge.py <number>`; the squash title follows the commit convention in the development policy. Delete the branch after merge.
- **A branch that joins several finished pull requests** can go in with `merge.py <number> --join`. The first parent of the merge is `dev`, and every commit of the branch enters the history as it is, so GitHub shows each joined pull request as merged. Use it only where the parts have to be checked together, such as many chapters whose pages are made once. Bring the parts in with `git merge --no-ff --signoff`, set each of them to base `dev`, and check after the merge that each one reads *merged*.

## What "fully done" means (promotion from `dev` to `main`)

A release pull request `dev → main` is opened when a unit of work is complete:

1. Every task it includes is marked `done` in `.tasks/`, with its exit criteria met.
2. Cross-references are consistent (ids exist, links resolve, the spec and the books agree).
3. For code (from Gate 0 on): conformance, tests and benchmarks pass on every tier-1 target; no known regression.
4. The changelog or the register (DECISIONS, GAPS, RESULTS) records what changed.

The release pull request is merged with a **merge commit** (not squash) so `main` keeps the record of what was promoted, and is tagged.

## Tags and versions

- Design phase: `design-YYYY.MM.DD` tags on `main` mark consistent snapshots of the spec and books (for example `design-2026.12.10`).
- From Gate 0: semantic versions `vMAJOR.MINOR.PATCH`, pre-releases `-alpha.N`, `-beta.N`, `-rc.N`. Toolchain, std and runtime release in lockstep; batteries release as battery sets; frameworks as platform sets (spec/TOOLING-RELEASE.md).

## Hotfixes

Branch `hotfix/<topic>` from `main`, pull request into `main`, then immediately cherry-pick or merge the same change into `dev`.

# Contributing to Kovar

Kovar is being built in stages, and stage 1 (the executable specification) started on 23 December 2026. A repository accepts implementation code from the stage that the [build plan](https://github.com/kovar-run/kovar/blob/dev/plan/05-stages.md) assigns to it; its `.tasks/board.md` shows what is open. Improvements to the documents and tests are welcome everywhere.

## Before you open a pull request

1. Branch from `dev`, one task per branch.
2. Add or change the test and the documentation with your change. `.docs/testing.md` and `.docs/documentation.md` say how in each repository.
3. Run `./check`. `merge.py` runs the same command before it merges, and it needs only Python 3.11 or newer and git unless `.dev/setup.md` says more.
4. Commit with `git commit -s` and a Conventional Commits subject, then open the pull request into `dev`.

## Ground rules

- **Faster than Rust, and never less safe.** That is the goal of every feature, library and tool, and equal is not enough. The hard rule at the top of each `AGENTS.md` says when something is done.
- **Developer Certificate of Origin.** Every commit carries a `Signed-off-by:` line (`git commit -s`). There is no CLA, so no single party can relicense the project (KD-141).
- **Licences.** Code is `MIT OR Apache-2.0`; specification, books and website text are CC BY 4.0. Your contribution comes in under the licence of the files you change.
- **The spec wins.** When a book and the spec disagree, the spec in [`kovar-run/spec`](https://github.com/kovar-run/spec) is normative. Report the difference as a gap.
- **Decisions have ids.** Language decisions are `KD-nn`, frameworks `FD-nn`, brand `BR-nn`, gaps `GP-nn`, laws `L-nn`. Never reuse an id; take the next free one from the register you change.
- **Evidence before claims.** Public claims follow the claims policy (brand book part 3.3, GOVERNANCE §3): no unmeasured numbers.
- **Conduct.** The [code of conduct](https://github.com/kovar-run/.github/blob/dev/CODE_OF_CONDUCT.md) applies everywhere.

## How a language change lands

A language change is a request for comments; [GOVERNANCE.md](https://github.com/kovar-run/.github/blob/dev/GOVERNANCE.md) has the steps. A rule change, its conformance fixture, its TLA+ or Lean model and (later) its implementation are reviewed together. Because they live in different repositories, open the spec PR first and link the matching PRs in `conformance`, `verification` and `kovar`.

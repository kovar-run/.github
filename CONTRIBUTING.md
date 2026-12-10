# Contributing to Kovar

Kovar is in its **design phase**: the specification, the books and the build plan come first, and no implementation code is accepted yet. Issues and pull requests that improve the design documents are welcome.

## Ground rules

- **Developer Certificate of Origin.** Every commit carries a `Signed-off-by:` line (`git commit -s`). There is no CLA, so no single party can relicense the project (KD-141).
- **Licences.** Code is `MIT OR Apache-2.0`; specification, books and website text are CC BY 4.0. Your contribution comes in under the licence of the files you change.
- **The spec wins.** When a book and the spec disagree, the spec in [`kovar-run/spec`](https://github.com/kovar-run/spec) is normative. Report the difference as a gap.
- **Decisions have ids.** Language decisions are `KD-nn`, frameworks `FD-nn`, brand `BR-nn`, gaps `GP-nn`, laws `L-nn`. Never reuse an id; take the next free one from the register you change.
- **Evidence before claims.** Public claims follow the claims policy (brand book part 3.3, GOVERNANCE §3): no unmeasured numbers.

## How a language change lands

A rule change, its conformance fixture, its TLA+ or Lean model and (later) its implementation are reviewed together. While the repositories are split, open the spec PR first and link the matching PRs in `conformance`, `verification` and `kovar`.

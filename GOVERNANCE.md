# How the Kovar project is run

This page describes how the project works today. The rules for licences, public claims, evidence and scope are normative and live in [`spec/GOVERNANCE.md`](https://github.com/kovar-run/spec/blob/dev/spec/GOVERNANCE.md).

## Roles

| Role | Who | What they do |
|---|---|---|
| Project lead | Avaye ([@Procaseycash](https://github.com/Procaseycash)) | decides direction, accepts language decisions, appoints maintainers |
| Editor | whoever the lead delegates to, including AI agents | drafts and decides within the delegation; the register records it as "delegated" |
| Maintainer | none yet besides the lead | reviews and merges in the repositories they are named for |
| Contributor | anyone with a merged change | — |

Maintainers will be listed here when they are appointed. A steering group or foundation is planned for after 1.0 (WP-21.16).

## How a change is decided

| Change | Where | Decided by |
|---|---|---|
| Fix, test, documentation | pull request | its author, once `check` is green |
| Tooling or layout of one repository | ADR in its `.docs/adr/`, in the same pull request | its author, once `check` is green |
| Shared policy or `flow/` | pull request here | project lead |
| Language, std, tooling, ecosystem, laws | request for comments (RFC), below | project lead |

While the repositories are private, authors merge their own pull requests ([development policy](policies/development-policy.md)). One reviewer becomes the rule before the public launch.

## Requests for comments

An RFC is an issue and a pull request, not a separate document store.

1. **Issue.** Open a *Design change* issue in [`spec`](https://github.com/kovar-run/spec), or in [`book`](https://github.com/kovar-run/book) for frameworks: the problem, the options and a proposal.
2. **Draft.** Open a pull request with the spec text and a register entry marked Draft, using the next free id. That id names the RFC.
3. **Evidence.** Link the fixture in `conformance`, the model in `verification` when it concerns concurrency, resources or protocols, and the book text.
4. **Comments.** While the repositories are private, the lead may decide at once. After the public launch an RFC stays open for at least 14 days *(proposal)*.
5. **Decision.** The entry becomes Decided with the date, the reason and the rejected options, or it is closed with the reason. The linked pull requests merge together.

A decision can be reopened with new evidence. It gets a new entry that names the old one; ids are never reused.

## Conduct and security

Everyone follows the [code of conduct](CODE_OF_CONDUCT.md). Security reports follow [SECURITY.md](SECURITY.md).

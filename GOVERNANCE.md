# How the Kovar project is run

This page describes how the project works today. The rules for licences, public claims, evidence and scope are normative and live in [`spec/GOVERNANCE.md`](https://github.com/kovar-run/spec/blob/dev/spec/GOVERNANCE.md).

## Roles

| Role | Who | What they do |
|---|---|---|
| Project lead | Avaye ([@Procaseycash](https://github.com/Procaseycash)) | decides direction, accepts language decisions, appoints maintainers |
| Editor | whoever the lead delegates to, including AI agents | drafts and decides within the delegation; the register records it as "delegated" |
| Maintainer | none yet besides the lead | reviews and merges in the repositories they are named for |
| Team member | whoever the lead has taken into the team | writes changes and opens pull requests |
| Contributor | anyone who opened an issue that was accepted | reports, ideas and code in issues |

Maintainers will be listed here when they are appointed. A steering group or foundation is planned for after 1.0 (WP-21.16).

## Who changes what

Outside contributions are issues, and may show code. Only the team opens pull requests, and GitHub is set so in every repository. A person of the team gives an issue from outside the label `accepted` before anybody, an AI agent included, works on it. Anybody can ask to join the team with the issue *Join the team*; the project lead decides. [CONTRIBUTING.md](CONTRIBUTING.md) says how all of this works.

## How a change is decided

| Change | Where | Decided by |
|---|---|---|
| Fix, test, documentation | pull request | its author, once `check` is green |
| Tooling or layout of one repository | ADR in its `.docs/adr/`, in the same pull request | its author, once `check` is green |
| Shared policy or `flow/` | pull request here | project lead |
| Language, std, tooling, ecosystem, laws | request for comments (RFC), below | project lead |

Somebody who did not write a change tests and merges it ([development policy](policies/development-policy.md)). Once there is a second maintainer, a maintainer's review is needed too.

## Requests for comments

An RFC is an issue and a pull request, not a separate document store. Everybody can write the issue and comment; the team writes the pull request.

1. **Issue.** Open a *Design change* issue in [`spec`](https://github.com/kovar-run/spec), or in [`book`](https://github.com/kovar-run/book) for frameworks: the problem, the options and a proposal.
2. **Draft.** Open a pull request with the spec text and a register entry marked Draft, using the next free id. That id names the RFC.
3. **Evidence.** Link the fixture in `conformance`, the model in `verification` when it concerns concurrency, resources or protocols, and the book text.
4. **Comments.** An RFC stays open for comments for at least 14 days *(proposal)*. While the repositories are private nobody outside can comment, and the lead may decide at once.
5. **Decision.** The entry becomes Decided with the date, the reason and the rejected options, or it is closed with the reason. The linked pull requests merge together.

A decision can be reopened with new evidence. It gets a new entry that names the old one; ids are never reused.

## Conduct and security

Everyone follows the [code of conduct](CODE_OF_CONDUCT.md). Security reports follow [SECURITY.md](SECURITY.md).

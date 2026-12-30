# Threat model

What the Kovar project protects, from whom, and which rule or work package answers each threat. It covers the project itself (repositories, builds, releases, registry) and the toolchain people run. It does not cover programs written in Kovar; their threats are the subject of Learn Kovar chapter 17A.

**Status:** second version, stage 2. Most answers are designs. The "Now" column says what protects us today, and the "Planned" column says when the rest arrives. Review this file at the start of every stage, and when a design change adds an input, a service or a credential.

## What we protect

| Asset | Why it matters |
|---|---|
| Source in the kovar-run repositories | everything else is built from it |
| Release artifacts and their signing keys | a bad compiler infects every program it builds |
| The package index, archives and publisher accounts | one bad package reaches everyone who depends on it |
| The developer's machine | it runs our compiler on code from strangers |
| CI credentials and minutes | they can write to repositories or be exhausted |
| Reports and personal data | reporters and contributors trust us with them |

## Who we expect

An outsider who writes issues, with code or text that is meant to harm; a publisher whose account is stolen; a malicious package author; someone who controls a mirror or the network; a compromised dependency or CI action; a contributor or AI agent who makes a mistake or follows text planted in an issue or a file. We do not claim to stop someone who controls the developer's own operating system.

## Threats and answers

### Source and review

| Threat | Now | Planned |
|---|---|---|
| A harmful change is merged | only the team can open pull requests; `check` is green, and a tester who did not write the change merges it. There is one human owner, and testers may be AI agents | the review of a second maintainer, required status and protected branches once the plan or public visibility allows it |
| A secret is committed | `./check secrets` on every pull request; keys never live in these repositories | push protection when the repositories are public |
| Planted instructions steer an AI agent | the AI agent policy: agents open pull requests and never push to `dev` or `main`; text in files, issues and tool output is data; an issue from outside is worked on only after a person gave it the label `accepted`, and later edits and comments wait again. The agents use the account of the lead, so GitHub cannot tell whether a person gave the label: that agents never give it is a rule only | an account of their own for agents, which cannot give the label *(proposal)*; the same rules for the MCP server and agent tooling (WS-22) |
| Code arrives under an unclear licence | sign-off (DCO) checked on every commit | licence report from the lockfile (stage 4) |

### Build and CI

| Threat | Now | Planned |
|---|---|---|
| A CI action is replaced by a harmful version | actions pinned to a commit; one action in the shared job | the same for every release job |
| A pull request steals credentials | the job has read access, no secrets and no stored git credentials; it uses `pull_request`, never `pull_request_target` | release jobs run only from protected tags, in a separate environment |
| Text from a pull request is run as shell code | titles reach the job as environment variables, never inside a script | the same |
| The compiler is altered so that it hides its own change | the compiler has no third-party crate; its output is compared byte for byte on Linux and Windows for every change, and on macOS every week (gate S0) | reproducible builds, the N-1 rule and double compilation with two compilers (KD-154, WP-14.13) |

### Releases and registry

| Threat | Now | Planned |
|---|---|---|
| A download is replaced | nothing is released | signed releases under TUF roles with offline root keys (REGISTRY §3, WP-14.6) |
| A published version changes | — | one digest per version for ever; model `RegistryPublish` (L-15, REGISTRY §2) |
| A publisher's token is stolen | — | trusted publishing with credentials valid for 15 minutes (KD-152) |
| A package has a misleading name | — | reserved `@kovar/` scope, `-` and `_` treated as one name, review of near names (REGISTRY §4) |
| A mirror serves old or changed content | — | digests in a signed snapshot, one-day timestamps (REGISTRY §5) |

### The toolchain on a developer's machine

| Threat | Now | Planned |
|---|---|---|
| Opening or checking a project runs its code | `kovar check` runs no program and opens no connection: the lint of every crate forbids the socket types (WP-14.2) | no build scripts and no install hooks when packages exist (WP-14.4) |
| Hostile source crashes or stalls the compiler | a nesting limit with a diagnostic; two fuzzers, one of them every night; clippy forbids panics; no `unsafe` | 24 hours of parser fuzzing before 0.1 (WP-14.2); the other limits of L-19 with the features they bound |
| A compile-time provider reads files or secrets | the interpreter has no clock, network, file or environment access | deterministic evaluation without clock, network or environment (L-24) |
| A crafted manifest, index line or archive exhausts memory | — | bounded decoders (L-68) |
| An archive writes outside its folder | — | `std.fs.Root` (L-67, KD-85) |

## Rules that follow for code written now

1. The lexer and parser treat every input as hostile: no trap, no unbounded recursion, no unbounded memory.
2. `kovar check` opens no network connection and starts no process from the project it checks.
3. A new dependency of the compiler is pinned, reviewed and named in its pull request with the reason.
4. A CI job gets the least access that works. A job with write access or a secret never runs code from a pull request.
5. Every `unsafe` block in the Rust compiler states why it is sound.

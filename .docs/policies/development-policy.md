# Development policy

## Phase rule

**Building started on 23 December 2026 with stage 1 (Gate 0).** Implementation code is accepted in a repository from the stage that the build plan assigns to it (its first package in `.tasks/board.md`). Before that stage, a repository takes design documents, consistency tests, formats, scaffolding and tooling. The website (Pug + TypeScript + Bun) is built now and rebuilt on Kovar Frameworks later (BR-16).

## Commits

- **Conventional Commits**: `type(scope): summary` in the imperative, at most 72 characters; types as in the branching policy.
- **DCO**: every commit has `Signed-off-by:` (`git commit -s`). No CLA.
- Reference the task and register ids in the body: `Task: WS-08/WP-08.4`, `Decision: KD-147`.
- Author, committer and sign-off are always `Procaseycash <19539984+Procaseycash@users.noreply.github.com>`. No `Co-Authored-By:` or other trailer names an agent, and no "Generated with" line or session link is added. `./check` refuses a commit that breaks this, and `merge.py` writes the commit of the merge with the same name. The merge button of GitHub would put the name and the address of the profile there, so it is not used.

## Pull requests

- **Only the team opens pull requests.** Outside contributions are issues, and may show code ([CONTRIBUTING.md](https://github.com/kovar-run/.github/blob/dev/CONTRIBUTING.md)). GitHub is set so in every repository (`pull_request_creation_policy`: `collaborators_only`).
- Target `dev`. Fill in the template: what, why, ids touched, how it was checked.
- Somebody who did not write the change tests it and merges it into `dev`, when `check` is green on its last commit and the pull requests it depends on are in ([builders and testers](builders-and-testers.md)). This includes AI agents. A comment from Avaye on a pull request is settled first.
- Once there is a second maintainer, a change also needs the review of a maintainer who did not write it. A design change needs the owner of the spec, and a release pull request into `main` needs Avaye's approval.
- Code from an issue is used only when its author said there that they may give it, and nothing in it says that it belongs to somebody else (a name, a notice, another licence). In doubt, write it anew without it. The pull request says `Fixes #<n>` and names them, unless they do not want that.
- Keep pull requests small (one task). Large mechanical moves go in their own pull request.

## Quality gates

`./check` passes before every merge ([testing policy](testing-policy.md)). Each repository lists the steps below in its `.dev/flow.toml`.

| Repository kind | Must pass before merge |
|---|---|
| spec, book | links resolve; ids exist and are unique; generated pages build with every image |
| verification | every changed model's TLC runs reproduce RESULTS.md |
| code (from its first stage) | build, unit tests, conformance subset, formatter, linter, no new warnings |
| compilers, runtime, std, batteries | the same, and no program slower than the limits of the [performance policy](performance-policy.md) |
| repositories without code yet | consistency tests between their documents, tables and folders |
| website | `bun run check` and `bun run build` |

## Licences

Code `MIT OR Apache-2.0`; specification, books and website text CC BY 4.0; examples inside text also CC0. Do not add third-party content without a compatible licence and attribution. The Kovar name and logo follow TRADEMARKS.md.

## Security and secrets

- Never commit secrets, tokens, private keys or personal data. Add files by name, not with `git add -A` or `git add .`, and read `git show --stat` before a push: the dump of a program that crashed (`core`) holds its environment, tokens too. `./check --commits origin/dev` looks for tokens in every file and commit of the branch, and refuses new binary files over 1 MB that `[files] large` in `.dev/flow.toml` does not name. A token that was pushed is replaced at once; taking the commit away is not enough. Signing keys live only in the private infra repository.
- Report vulnerabilities privately (SECURITY.md).
- Dependencies are pinned and reviewed; supply-chain rules follow spec/REGISTRY.md and ECOSYSTEM.md.

# Development policy

## Phase rule

**Building started on 23 December 2026 with stage 1 (Gate 0).** Implementation code is accepted in a repository from the stage that the build plan assigns to it (its first package in `.tasks/board.md`). Before that stage, a repository takes design documents, consistency tests, formats, scaffolding and tooling. The website (Pug + TypeScript + Bun) is built now and rebuilt on Kovar Frameworks later (BR-16).

## Commits

- **Conventional Commits**: `type(scope): summary` in the imperative, at most 72 characters; types as in the branching policy.
- **DCO**: every commit has `Signed-off-by:` (`git commit -s`). No CLA.
- Reference the task and register ids in the body: `Task: WS-08/WP-08.4`, `Decision: KD-147`.
- Author, committer and sign-off are always `Procaseycash <19539984+Procaseycash@users.noreply.github.com>`. No `Co-Authored-By:` or other trailer names an agent, and no "Generated with" line or session link is added. `./check` refuses a commit that breaks this, and `merge.py` writes the commit of the merge with the same name. The merge button of GitHub would put the name and the address of the profile there, so it is not used.

## Pull requests

- Target `dev`. Fill in the template: what, why, ids touched, how it was checked.
- While the repositories are private, the author merges their own pull request into `dev` as soon as `check` is green on its last commit and the pull requests it depends on are in (Avaye, 23 December 2026). This includes AI agents. A comment from Avaye on a pull request is settled first.
- Before the public launch this becomes at least one review from a maintainer, with the spec owner for design changes. A release pull request into `main` needs Avaye's approval now.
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

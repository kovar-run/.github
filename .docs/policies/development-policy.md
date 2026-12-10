# Development policy

## Phase rule

Until a repository's first gate (see `.tasks/`), only design documents, scaffolding and tooling for the documents are accepted. Implementation code starts with the stage that the build plan assigns to that repository. Exception: the website (Pug + TypeScript + Bun), which is built now and rebuilt in Kovar later.

## Commits

- **Conventional Commits**: `type(scope): summary` in the imperative, at most 72 characters; types as in the branching policy.
- **DCO**: every commit has `Signed-off-by:` (`git commit -s`). No CLA.
- Reference the task and register ids in the body: `Task: WS-08/WP-08.4`, `Decision: KD-147`.
- AI-assisted commits add a `Co-Authored-By:` trailer naming the agent.

## Pull requests

- Target `dev`. Fill in the template: what, why, ids touched, how it was checked.
- At least one review from a maintainer; design changes also need the spec owner.
- Keep pull requests small (one task). Large mechanical moves go in their own pull request.

## Quality gates

| Repository kind | Must pass before merge |
|---|---|
| spec, book | links resolve; ids exist and are unique; spelling and style lint |
| verification | every changed model's TLC runs reproduce RESULTS.md |
| code (from Gate 0) | build, unit tests, conformance subset, formatter, linter, no new warnings |
| website | `bun run check` and `bun run build` |

## Licences

Code `MIT OR Apache-2.0`; specification, books and website text CC BY 4.0; examples inside text also CC0. Do not add third-party content without a compatible licence and attribution. The Kovar name and logo follow TRADEMARKS.md.

## Security and secrets

- Never commit secrets, tokens, private keys or personal data. Signing keys live only in the private infra repository.
- Report vulnerabilities privately (SECURITY.md).
- Dependencies are pinned and reviewed; supply-chain rules follow spec/REGISTRY.md and ECOSYSTEM.md.

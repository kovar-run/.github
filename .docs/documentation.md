# Documentation in kovar-run/.github

The rules for all repositories are in the [documentation policy](policies/documentation-policy.md).

| For | Where |
|---|---|
| readers | `profile/README.md` (the public front page), `policies/`, `CONTRIBUTING.md`, `SECURITY.md` |
| contributors and agents | `.docs/`: [overview](overview.md), [testing](testing.md), policies, `architecture/`, `adr/` |
| work in progress | `.tasks/`: the board, work streams and task files |

## Change the documentation

A policy or shared file changes here first, then `python3 flow/sync.py` copies it to the other repositories. The front page follows the claims policy: no unmeasured numbers.

1. Change the text in the same pull request as the behaviour it describes.
2. Run `./check`. It proves that links and anchors resolve and that code blocks name their language: `kovar` for Kovar code, `text` for output and diagrams.
3. Say what is implemented and what is planned. Nothing is described as working before it works.
4. Record a tooling or layout choice as an ADR in [`adr/`](adr). A language or design choice goes to its register first ([design policy](policies/design-policy.md)).

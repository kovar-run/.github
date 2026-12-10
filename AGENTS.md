# AGENTS.md: kovar-run/.github

This file is the single source of instructions for AI agents (and a quick start for people) in this repository. `CLAUDE.md` and the files in `.dev/agents/` point here.

## What this repository is

`kovar-run/.github` holds the organisation profile, default community files and the canonical policies. Kovar is in its **design phase**: the spec and books come first, implementation follows the gates in the build plan (kovar-run/kovar `plan/`).

## Read before you work

1. This file.
2. [`.tasks/board.md`](.tasks/board.md): what is being worked on now.
3. [`.docs/policies/`](.docs/policies): branching and release, design, development, documentation, AI agents, tasks.
4. [`.docs/README.md`](.docs/README.md): this repository's working docs.

## Layout

- `profile/README.md` the org front page
- `policies/` canonical policies copied into every repo's `.docs/policies/`
- `PULL_REQUEST_TEMPLATE.md`, `ISSUE_TEMPLATE/` defaults for every repo
- `.docs/` working docs and policies · `.tasks/` work streams and tasks · `.dev/` agent setup, playbooks and session logs

## Work streams that live here

- [WS-14 Security and supply chain](.tasks/streams/WS-14-security-and-supply-chain.md)
- [WS-21 Community, governance and adoption](.tasks/streams/WS-21-community-governance-and-adoption.md)

## Setup

- Markdown only.

## Rules

- Branch from **`dev`** (`<type>/<topic>`); pull requests target `dev`. Never push to `main`; `main` only receives fully done work through a release pull request.
- One task per branch; mark it in `.tasks/` (`in-progress (<agent>)`), and log your session in `.dev/sessions/`.
- Conventional Commits, `Signed-off-by:` (DCO), `Co-Authored-By:` for the agent.
- Do not invent design decisions. Propose them as Draft entries in the right register (KD, GP, FD, BR, EC) with the next free id, and mark assumptions **(guess)**.
- The spec (kovar-run/spec) is normative. Where this repository differs, report a gap.
- Never commit secrets or personal data. Generated files are changed through their generator.

## Before you open a pull request

After changing a policy here, copy it to every repo's `.docs/policies/` in the same week.

Fill in the pull request template and link the task.

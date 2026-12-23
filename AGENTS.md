# AGENTS.md: kovar-run/.github

This file is the single source of instructions for AI agents (and a quick start for people) in this repository. `CLAUDE.md` and the files in `.dev/agents/` point here.

## What this repository is

`kovar-run/.github` holds the organisation profile, default community files and the canonical policies. Kovar is being built in stages (kovar-run/kovar `plan/05-stages.md`); stage 1 started on 23 December 2026. This repository's first packages are in stage 1.

## Read before you work

1. This file.
2. [`.tasks/plan.md`](.tasks/plan.md): who leads this repository, what comes next and what can be done at the same time; and [`.tasks/board.md`](.tasks/board.md): what is being worked on now.
3. [`.docs/policies/`](.docs/policies): branching and release, design, development, testing, performance, documentation, AI agents, tasks.
4. [`.docs/testing.md`](.docs/testing.md) and [`.docs/documentation.md`](.docs/documentation.md): how this repository is tested and documented.
5. [`.docs/README.md`](.docs/README.md): this repository's other working docs.

## Layout

- `profile/README.md` the org front page
- `policies/` canonical policies copied into every repo's `.docs/policies/`
- `flow/` the shared `./check` command, its CI job and the tool that copies shared files to every repo
- `security/threat-model.md` what the project protects and how
- `GOVERNANCE.md`, `CODE_OF_CONDUCT.md`, `CONTRIBUTING.md`, `SECURITY.md` how the project is run
- `PULL_REQUEST_TEMPLATE.md`, `ISSUE_TEMPLATE/` defaults for every repo
- `.docs/` working docs and policies · `.tasks/` work streams and tasks · `.dev/` agent setup, playbooks and session logs

## Work streams that live here

- [WS-14 Security and supply chain](.tasks/streams/WS-14-security-and-supply-chain.md)
- [WS-21 Community, governance and adoption](.tasks/streams/WS-21-community-governance-and-adoption.md)

## Setup

- Markdown and Python (standard library only).
- `./check` needs Python 3.11 or newer and git.

## Rules

- Branch from **`dev`** (`<type>/<topic>`); pull requests target `dev`. Never push to `main`; `main` only receives fully done work through a release pull request.
- Each repository has one lead agent. It may split its plan among up to three sub-agents, and it asks another repository's lead instead of changing that repository ([repository leads](.docs/policies/repository-leads.md)).
- One task per branch; mark it in `.tasks/` (`in-progress (<agent>)`), and log your session in `.dev/sessions/`.
- Conventional Commits, `Signed-off-by:` (DCO), `Co-Authored-By:` for the agent.
- Do not invent design decisions. Propose them as Draft entries in the right register (KD, GP, FD, BR, EC) with the next free id, and mark assumptions **(guess)**.
- The spec (kovar-run/spec) is normative. Where this repository differs, report a gap.
- Never commit secrets or personal data. Generated files are changed through their generator.

## Before you open a pull request

Run `./check`; CI runs the same command. Change the tests and the documentation together with what they describe.

After changing a policy or a file in `flow/`, run `python3 flow/sync.py .` here, and copy it to every other repo with the same tool in the same week (`flow/README.md`).

Fill in the pull request template and link the task.

# Kovar policies

These policies apply to every repository in the kovar-run organisation. The canonical copy lives in [`kovar-run/.github`](https://github.com/kovar-run/.github/tree/main/policies); each repository carries a copy in `.docs/policies/` so people and agents can read them offline. Change a policy here, then run `python3 flow/sync.py` with the paths of the other clones; `./check` fails in a repository whose copy was edited by hand.

| Policy | What it settles |
|---|---|
| [branching-and-release.md](branching-and-release.md) | `dev` and `main`, branch names, merges, tags, hotfixes |
| [repositories-policy.md](repositories-policy.md) | which code goes into which repository, and how they use each other's code |
| [repository-leads.md](repository-leads.md) | who leads a repository, how a lead uses sub-agents, and how it asks another repository for something |
| [builders-and-testers.md](builders-and-testers.md) | who builds, who tests and merges, and whose turn it is with a pull request |
| [design-policy.md](design-policy.md) | how a design choice is made, recorded and kept consistent |
| [development-policy.md](development-policy.md) | when code starts, commits, reviews, quality gates, licences, security |
| [testing-policy.md](testing-policy.md) | the one check command, what to test, and CI |
| [performance-policy.md](performance-policy.md) | how code gets fast, how that is measured, and what stops a change |
| [documentation-policy.md](documentation-policy.md) | how the books, specs and READMEs are written |
| [ai-agent-policy.md](ai-agent-policy.md) | how AI agents work in these repositories |
| [tasks-policy.md](tasks-policy.md) | how work streams and tasks are tracked in `.tasks/` |
| [work-process.md](work-process.md) | how work moves across repositories, and the one-machine-per-stream option |

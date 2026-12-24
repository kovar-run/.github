# Repository leads

How the work is divided once code lives in the repository that owns it. Avaye decided on 23 December 2026 that each repository gets its own agent with its own work plan, and that this agent manages its own sub-agents.

Which agent leads which repository, the order in which code still moves, and when this way of working starts are in the build plan: kovar-run/kovar [`plan/10-repository-leads.md`](https://github.com/kovar-run/kovar/blob/dev/plan/10-repository-leads.md).

## The lead

1. **One lead for each repository.** A lead can have more than one, when they change together. No repository has two. `kovar` is large, so its lead shares it with area leads, and each folder there has one of them.
2. **The lead owns the result.** It picks the next work package, splits it, reviews every change, runs `./check`, merges into `dev`, and keeps the plan, the board and the task files true.
3. **The plan is `.tasks/plan.md`.** It says what comes next and in what order, which parts can be done at the same time, and what the repository needs from others and gives to them. The packages come from the build plan. The state of a package is in its task file and stream, not in the plan.
4. **The lead stays in its repository.** It reads the others and never pushes to them.

## Sub-agents

A lead uses sub-agents when parts of a package do not touch the same files. Otherwise it does the work itself.

1. **One task, one folder, one branch.** Each sub-agent gets a goal, the folders it may change, the rules and files to read, and the command that proves it is done. It works in its own git worktree.
2. **At most three at once** **(guess)**, and only one that builds a compiler on the same machine.
3. **Shared files belong to the lead:** the plan, the board, registers, `Cargo.toml`, lock files, `AGENTS.md`, generated files.
4. **A sub-agent returns a branch.** It does not merge, does not write to other repositories, does not take ids from a register and does not start agents of its own.
5. **The lead reads the change before it merges it.** Small changes that belong together go into one pull request, because `./check` runs before each merge.

## When something is needed from another repository

1. **Look first.** The package may have it already: `python3 .dev/flow/packages.py update <name>`.
2. **Ask with an issue in the repository that owns it.** The title says what is needed. The text says why, which package of yours waits for it, and the smallest thing that would do, with an example or a failing test. Then tell its lead.
3. **The owner answers the same day:** takes it into its plan, proposes another way, or says no with the reason. What stops another repository goes first.
4. **Go on with something else meanwhile.** Never copy the code, never build a second version of it, and never work around a bug of the other repository without an issue that is named in the code.
5. **The owner merges and publishes. Then the one who asked pins the new version** in a pull request of its own. The order for changes on both sides is in the [repositories policy](repositories-policy.md).

A change of the language starts in `spec`, also when a compiler found the need for it.

Only three kinds of change reach into other repositories: the shared files, which the lead of `.github` copies with `flow/sync.py`; newer pins of packages, from the round below; and a fix that the owner asked for in the issue.

## The round

Every few hours, the lead of `.github` runs `python3 flow/round.py ..` beside clones of all repositories (Avaye asked for it on 24 December 2026). It lists old pins, old shared files and every open pull request.

1. **A newer package is pinned** when `./check` passes with it. When it fails, the lead of the repository gets an issue with the output, and the old pin stays.
2. **A pull request that is finished is merged** by its owner. One with a conflict, or without a change for a day, gets a question.
3. **Nothing waits without a reason.** A pull request that waits for another one says so in its first lines.

## When leads disagree

The spec decides what is right. The [design policy](design-policy.md) decides how a new choice is made. The build plan decides what goes first. If none of them does, the coordinator of the project decides, and asks Avaye when the goal would change.

## Handing over

A lead that stops leaves the repository so that another agent can go on without asking:

- its pull requests are merged or closed, and no branch holds work that nobody knows of
- each open task file says what is done, what is left and what was tried
- `.tasks/plan.md` has the next step at the top
- the last session log in `.dev/sessions/` names what surprised it

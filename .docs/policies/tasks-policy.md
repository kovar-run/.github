# Tasks policy

Work is planned in the build plan (kovar `plan/05-stages.md`, `plan/06-workstreams.md`) and tracked per repository in `.tasks/`.

## Layout

```text
.tasks/
├── README.md        this format, for the repository
├── board.md         Now / Next / Later for this repository
├── plan.md          who leads, in what order, what can be done at the same time, needs and gives
├── streams/         one file per work stream that touches this repository (WS-nn)
└── items/           one file per task once it is picked up: WP-<ws>.<stage>-<slug>.md
```

## Ids and states

- Work streams `WS-01…WS-24` and work packages `WP-<ws>.<stage>` come from the build plan; never invent a new numbering. Split a package into tasks as `WP-08.4a`, `WP-08.4b`.
- States: `todo` → `in-progress (<who>)` → `review (<PR link>)` → `done (<date>)`; or `blocked (<reason>)`.
- A task file has: goal, exit criteria, inputs (ids, files), steps, and a log. The template is in `.tasks/README.md`. `./check tasks` verifies ids and states.
- A task is `done` only when its pull request is merged into `dev` and its exit criteria hold. Promotion to `main` follows the branching policy.

## New work

What is left for Kovar is counted from the rows in `.tasks/streams/` of all repositories, so work without a row is not in the plan (asked for by Avaye on 24 December 2026).

- **New work gets its row in the same pull request that adds or adopts it.** The row goes below its package, with the number of the package and a letter: `| WP-09.4b | 4 · 0.3 | M2 … | what, with the KD id | todo |`.
- Work for another repository is an issue there until its lead adds the row.
- The pull request that finishes work sets the row to `done (<date>)` and ticks it in `board.md`. A package is done only when its rows with a letter are done too. `./check tasks` compares them.
- `merge.py` stops a pull request with a title that starts with `feat` when it changes nothing in `.tasks/`.

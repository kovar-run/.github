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

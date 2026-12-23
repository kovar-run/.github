# `.tasks/`: work streams and tasks for kovar-run/.github

Format and states: [`.docs/policies/tasks-policy.md`](../.docs/policies/tasks-policy.md). Source of the streams and packages: the build plan in kovar-run/kovar `plan/06-workstreams.md`.

| Path | Holds |
|---|---|
| [`board.md`](board.md) | Now / Next / Later |
| [`plan.md`](plan.md) | who leads, what comes next, what can be done at the same time |
| [`streams/`](streams) | one file per work stream with every package by stage |
| `items/` | one file per task in progress or done |

## Task template (`items/WP-<ws>.<stage>-<slug>.md`)

```markdown
# WP-nn.n: <title>

State: todo | in-progress (<who>) | review (<PR>) | done (<date>) | blocked (<why>)
Stream: WS-nn · Stage: n (<release>) · Milestone: Mn

## Goal
## Exit criteria
## Inputs (ids, files)
## Steps
- [ ] …
## Log
- YYYY-MM-DD <who>: …
```

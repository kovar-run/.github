# Work plan: kovar-run/.github

**Lead:** Organisation, together with `editors`.

The rules for leads and their sub-agents are in the [repository leads policy](../.docs/policies/repository-leads.md). The packages come from the build plan and are listed in [`streams/`](streams); their state is there, in `items/` and on the [board](board.md). This page says only what comes next and how it is divided.

## In this order

1. Watch the open pull requests of all repositories: conflicts between them, ids given out twice, and the ones without an owner. Settle who owns what when two leads overlap (`plan/10-repository-leads.md` of `kovar`).
2. Keep the links between the repositories working: a new package or a new user of one needs read access, which only an owner can give.
3. Copy shared files to all repositories in the week in which they change.
4. WP-14.4 and WP-14.6 with their stages: reproducible builds, signing.
5. The list for the day on which the repositories become public, `.docs/going-public.md`.

## At the same time

- one policy or tool for each sub-agent; copying to the other repositories is one task

`flow/` is changed by the lead only, because every repository runs it.

## Needs from others

- all repositories: a line in the map before a new folder

## Gives to others

- the policies, `./check`, the packages tool and the map
